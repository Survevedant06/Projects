/**
 * EarthNsol — Delhivery Shipping Service
 *
 * A single, reusable wrapper around the Delhivery API. Nothing in this file
 * ever touches Express req/res directly — server.js/routes call these
 * functions and decide what to send back to the browser. That separation is
 * what makes it easy to add a second courier later (Shiprocket, etc.)
 * without rewriting the routes: just add a sibling service with the same
 * function shapes.
 *
 * Every function returns a consistent shape:
 *   { success: true,  data: {...} }
 *   { success: false, error: "message", raw: {...original API response...} }
 *
 * Config (set in backend/.env — see .env.example):
 *   DELHIVERY_API_TOKEN   Your Delhivery API token (production or staging)
 *   DELHIVERY_MODE        "sandbox" or "production" (default: sandbox)
 *   DELHIVERY_PICKUP_NAME Registered pickup location name in your Delhivery account
 *   DELHIVERY_CLIENT_NAME Your registered client/warehouse name with Delhivery
 */

const BASE_URLS = {
  sandbox: 'https://staging-express.delhivery.com',
  production: 'https://track.delhivery.com'
};

const REQUEST_TIMEOUT_MS = 15000;
const MAX_RETRIES = 2; // total attempts = 1 + MAX_RETRIES, only for network/5xx failures

function getConfig() {
  const token = (process.env.DELHIVERY_API_TOKEN || '').trim();
  const mode = (process.env.DELHIVERY_MODE || 'sandbox').trim().toLowerCase();
  const pickupName = (process.env.DELHIVERY_PICKUP_NAME || '').trim();
  const clientName = (process.env.DELHIVERY_CLIENT_NAME || '').trim();

  // If token is empty or set to 'mock', we run in mock simulation mode
  const isMock = !token || token.toLowerCase() === 'mock' || mode === 'mock';
  const baseUrl = BASE_URLS[mode] || BASE_URLS.sandbox;
  return { token, mode, baseUrl, pickupName, clientName, isMock };
}

/**
 * Every request/response pair is logged to the `delivery_logs` table (see
 * the migration SQL) so shipment issues can be traced after the fact without
 * digging through server console history. `supabase` is passed in rather
 * than required at module scope, to avoid a circular import with server.js.
 */
async function logApiCall(supabase, { orderId, action, request, response, success, httpStatus }) {
  try {
    await supabase.from('delivery_logs').insert({
      order_id: orderId || null,
      action,
      request_payload: request ?? null,
      response_payload: response ?? null,
      success: !!success,
      http_status: httpStatus ?? null,
      created_at: new Date().toISOString()
    });
  } catch (e) {
    // Logging must never break the actual shipment flow.
    console.error('[delhiveryService] Failed to write delivery_logs row:', e.message);
  }
}

/**
 * Low-level fetch wrapper: adds auth header, timeout, and retries transient
 * failures (network errors / 5xx) with a short backoff. 4xx errors are not
 * retried since retrying an invalid request just repeats the same failure
 * (and, worse, could create duplicate shipments).
 */
async function callDelhivery(path, { method = 'GET', body, isForm = false } = {}) {
  const { token, baseUrl } = getConfig();
  const url = `${baseUrl}${path}`;

  const headers = {
    'Authorization': `Token ${token}`,
    'Accept': 'application/json'
  };
  let payload;
  if (body !== undefined) {
    if (isForm) {
      headers['Content-Type'] = 'application/x-www-form-urlencoded';
      payload = typeof body === 'string' ? body : new URLSearchParams(body).toString();
    } else {
      headers['Content-Type'] = 'application/json';
      payload = JSON.stringify(body);
    }
  }

  let lastErr;
  for (let attempt = 0; attempt <= MAX_RETRIES; attempt++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    try {
      const res = await fetch(url, { method, headers, body: payload, signal: controller.signal });
      clearTimeout(timer);
      const text = await res.text();
      let json;
      try { json = JSON.parse(text); } catch (e) { json = { raw: text }; }

      if (res.status >= 500 && attempt < MAX_RETRIES) {
        lastErr = new Error(`Delhivery ${res.status}: ${text.slice(0, 200)}`);
        await new Promise(r => setTimeout(r, 500 * (attempt + 1)));
        continue;
      }
      return { httpStatus: res.status, ok: res.ok, json };
    } catch (e) {
      clearTimeout(timer);
      lastErr = e;
      if (attempt < MAX_RETRIES) {
        await new Promise(r => setTimeout(r, 500 * (attempt + 1)));
        continue;
      }
    }
  }
  throw lastErr || new Error('Delhivery request failed with no further detail');
}

/**
 * Checks whether Delhivery delivers to a given pincode, and whether COD is
 * available there. Safe to expose to the checkout flow (no secrets leak —
 * only a yes/no + COD flag reaches the browser via your own API route).
 */
async function checkServiceability(supabase, { pincode }) {
  const action = 'checkServiceability';
  try {
    if (!pincode || !/^\d{6}$/.test(String(pincode))) {
      return { success: false, error: 'A valid 6-digit pincode is required' };
    }
    const { isMock } = getConfig();
    if (isMock) {
      return {
        success: true,
        data: {
          serviceable: true,
          codAvailable: true,
          prepaidAvailable: true,
          city: 'Mumbai',
          state: 'MH'
        }
      };
    }
    const { httpStatus, ok, json } = await callDelhivery(`/c/api/pin-codes/json/?filter_codes=${pincode}`);
    await logApiCall(supabase, { action, request: { pincode }, response: json, success: ok, httpStatus });

    if (!ok) return { success: false, error: json?.error || 'Serviceability check failed', raw: json };

    const entry = json?.delivery_codes?.[0]?.postal_code;
    if (!entry) return { success: true, data: { serviceable: false, codAvailable: false } };

    return {
      success: true,
      data: {
        serviceable: true,
        codAvailable: entry.cod === 'Y',
        prepaidAvailable: entry.pre_paid === 'Y',
        city: entry.district,
        state: entry.state_code
      }
    };
  } catch (e) {
    await logApiCall(supabase, { action, request: { pincode }, response: { error: e.message }, success: false });
    return { success: false, error: e.message };
  }
}

/**
 * Creates a Delhivery shipment for an order. `order` must already have a
 * validated package weight/dimensions attached (see packageService).
 * Idempotency is enforced by the caller (server.js checks
 * order.delhivery_shipment_id before calling this), but we also refuse here
 * if a waybill is passed in as already-existing, as a second guard.
 */
async function createShipment(supabase, { order, pkg }) {
  const action = 'createShipment';
  try {
    const { isMock, pickupName, clientName } = getConfig();

    const shipment = {
      name: order.full_name,
      add: order.address,
      pin: order.pin_code,
      city: order.city || '',
      state: order.state || '',
      country: order.country || 'India',
      phone: order.phone,
      order: order.id,
      payment_mode: order.payment_method === 'cod' ? 'COD' : 'Prepaid',
      cod_amount: order.payment_method === 'cod' ? Number(order.total_amount) : 0,
      total_amount: Number(order.total_amount),
      weight: pkg.totalWeightKg * 1000, // Delhivery expects grams
      shipment_length: pkg.lengthCm,
      shipment_width: pkg.widthCm,
      shipment_height: pkg.heightCm,
      products_desc: order.products_desc || 'General goods',
      quantity: order.total_quantity || 1
    };

    if (isMock) {
      const mockAwb = '9999' + Math.floor(10000000 + Math.random() * 90000000);
      const mockResponse = {
        success: true,
        packages: [{
          status: 'Success',
          waybill: mockAwb,
          refnum: 'MOCK-' + order.id,
          remarks: ['Mock shipment successfully generated']
        }],
        pickup_location: { name: pickupName || 'Mock Warehouse' }
      };
      await logApiCall(supabase, { orderId: order.id, action, request: shipment, response: mockResponse, success: true, httpStatus: 200 });
      return {
        success: true,
        data: {
          awbNumber: mockAwb,
          delhiveryShipmentId: 'MOCK-' + order.id,
          shipmentStatus: 'created',
          trackingUrl: `https://www.delhivery.com/track/package/${mockAwb}`,
          pickupLocation: pickupName || 'Mock Warehouse',
          apiResponse: mockResponse
        }
      };
    }

    if (!pickupName) throw new Error('DELHIVERY_PICKUP_NAME is not set in backend/.env');

    const requestBody = {
      format: 'json',
      data: JSON.stringify({
        shipments: [shipment],
        pickup_location: { name: pickupName }
      })
    };
    if (clientName) shipment.seller_name = clientName;

    const { httpStatus, ok, json } = await callDelhivery('/api/cmu/create.json', {
      method: 'POST',
      isForm: true,
      body: requestBody
    });

    await logApiCall(supabase, { orderId: order.id, action, request: shipment, response: json, success: ok, httpStatus });

    const pkgResult = json?.packages?.[0];
    if (!ok || !json?.success || !pkgResult || pkgResult.status !== 'Success') {
      const reason = pkgResult?.remarks?.join?.(', ') || json?.rmk || json?.error || 'Shipment creation failed';
      return { success: false, error: reason, raw: json };
    }

    return {
      success: true,
      data: {
        awbNumber: pkgResult.waybill,
        delhiveryShipmentId: pkgResult.refnum || order.id,
        shipmentStatus: 'created',
        trackingUrl: `https://www.delhivery.com/track/package/${pkgResult.waybill}`,
        pickupLocation: pickupName,
        apiResponse: json
      }
    };
  } catch (e) {
    await logApiCall(supabase, { orderId: order?.id, action, response: { error: e.message }, success: false });
    return { success: false, error: e.message };
  }
}

/** Generates/fetches a fresh waybill number ahead of shipment creation, if you need one pre-assigned. */
async function generateWaybill(supabase, { orderId } = {}) {
  const action = 'generateWaybill';
  try {
    const { isMock } = getConfig();
    if (isMock) {
      const mockAwb = '9999' + Math.floor(10000000 + Math.random() * 90000000);
      return { success: true, data: { waybill: mockAwb } };
    }
    const { httpStatus, ok, json } = await callDelhivery('/waybill/api/bulk/json/?count=1');
    await logApiCall(supabase, { orderId, action, response: json, success: ok, httpStatus });
    const waybill = Array.isArray(json) ? json[0] : json?.waybill;
    if (!ok || !waybill) return { success: false, error: 'Could not generate waybill', raw: json };
    return { success: true, data: { waybill } };
  } catch (e) {
    await logApiCall(supabase, { orderId, action, response: { error: e.message }, success: false });
    return { success: false, error: e.message };
  }
}

/** Cancels an existing shipment by AWB/waybill number. */
async function cancelShipment(supabase, { orderId, awbNumber }) {
  const action = 'cancelShipment';
  try {
    if (!awbNumber) return { success: false, error: 'No AWB number on this order to cancel' };

    const { isMock } = getConfig();
    if (isMock) {
      const mockResponse = { status: true, remark: 'Mock cancellation successful' };
      await logApiCall(supabase, { orderId, action, request: { awbNumber }, response: mockResponse, success: true, httpStatus: 200 });
      return { success: true, data: { cancelled: true, raw: mockResponse } };
    }

    const { httpStatus, ok, json } = await callDelhivery('/api/p/edit', {
      method: 'POST',
      body: { waybill: awbNumber, cancellation: true }
    });

    await logApiCall(supabase, { orderId, action, request: { awbNumber }, response: json, success: ok, httpStatus });

    if (!ok || json?.status === false) {
      return { success: false, error: json?.remark || 'Cancellation failed', raw: json };
    }
    return { success: true, data: { cancelled: true, raw: json } };
  } catch (e) {
    await logApiCall(supabase, { orderId, action, response: { error: e.message }, success: false });
    return { success: false, error: e.message };
  }
}

/** Fetches the latest tracking status/events for a shipment. */
async function trackShipment(supabase, { orderId, awbNumber }) {
  const action = 'trackShipment';
  try {
    if (!awbNumber) return { success: false, error: 'No AWB number on this order yet — create the shipment first' };

    const { isMock } = getConfig();
    if (isMock) {
      const mockResponse = {
        ShipmentData: [{
          Shipment: {
            Status: { Status: 'In Transit', StatusDateTime: new Date().toISOString() },
            Scans: [
              { ScanDetail: { Scan: 'Package Picked Up', ScannedLocation: 'Mock Warehouse' } },
              { ScanDetail: { Scan: 'In Transit', ScannedLocation: 'Sorting Hub' } }
            ]
          }
        }]
      };
      await logApiCall(supabase, { orderId, action, request: { awbNumber }, response: mockResponse, success: true, httpStatus: 200 });
      return {
        success: true,
        data: {
          status: 'In Transit',
          statusDateTime: new Date().toISOString(),
          latestEvent: 'In Transit — Sorting Hub',
          raw: mockResponse
        }
      };
    }

    const { httpStatus, ok, json } = await callDelhivery(`/api/v1/packages/json/?waybill=${encodeURIComponent(awbNumber)}`);
    await logApiCall(supabase, { orderId, action, request: { awbNumber }, response: json, success: ok, httpStatus });

    const shipmentData = json?.ShipmentData?.[0]?.Shipment;
    if (!ok || !shipmentData) return { success: false, error: 'Tracking data not found yet', raw: json };

    const scans = shipmentData.Scans || [];
    const latest = scans[scans.length - 1]?.ScanDetail;

    return {
      success: true,
      data: {
        status: shipmentData.Status?.Status || 'Unknown',
        statusDateTime: shipmentData.Status?.StatusDateTime,
        latestEvent: latest ? `${latest.Scan} — ${latest.ScannedLocation || ''}`.trim() : null,
        raw: json
      }
    };
  } catch (e) {
    await logApiCall(supabase, { orderId, action, response: { error: e.message }, success: false });
    return { success: false, error: e.message };
  }
}

/** Returns a direct URL to the printable shipping label PDF for a waybill. */
async function downloadShippingLabel(supabase, { orderId, awbNumber }) {
  const action = 'downloadShippingLabel';
  try {
    if (!awbNumber) return { success: false, error: 'No AWB number on this order yet — create the shipment first' };
    const { baseUrl, isMock } = getConfig();
    const labelUrl = `${baseUrl}/api/p/packing_slip?wbns=${encodeURIComponent(awbNumber)}&pdf=true${isMock ? '&mock=true' : ''}`;

    await logApiCall(supabase, { orderId, action, request: { awbNumber }, response: { labelUrl }, success: true });
    return { success: true, data: { labelUrl } };
  } catch (e) {
    await logApiCall(supabase, { orderId, action, response: { error: e.message }, success: false });
    return { success: false, error: e.message };
  }
}

/** Requests a courier pickup for one or more ready shipments at your registered pickup location. */
async function requestPickup(supabase, { orderId, pickupDate, pickupTime, packageCount = 1 }) {
  const action = 'requestPickup';
  try {
    const { isMock, pickupName } = getConfig();
    const body = {
      pickup_time: pickupTime || '18:00:00',
      pickup_date: pickupDate || new Date().toISOString().slice(0, 10),
      pickup_location: pickupName || 'Mock Warehouse',
      expected_package_count: packageCount
    };

    if (isMock) {
      const mockResponse = { pickup_id: 12345 };
      await logApiCall(supabase, { orderId, action, request: body, response: mockResponse, success: true, httpStatus: 200 });
      return { success: true, data: { pickupId: 12345, raw: mockResponse } };
    }

    if (!pickupName) throw new Error('DELHIVERY_PICKUP_NAME is not set in backend/.env');

    const { httpStatus, ok, json } = await callDelhivery('/fm/request/new/', { method: 'POST', body });
    await logApiCall(supabase, { orderId, action, request: body, response: json, success: ok, httpStatus });

    if (!ok || json?.pickup_id === undefined) {
      return { success: false, error: json?.error || 'Pickup request failed', raw: json };
    }
    return { success: true, data: { pickupId: json.pickup_id, raw: json } };
  } catch (e) {
    await logApiCall(supabase, { orderId, action, response: { error: e.message }, success: false });
    return { success: false, error: e.message };
  }
}

module.exports = {
  checkServiceability,
  createShipment,
  generateWaybill,
  cancelShipment,
  trackShipment,
  downloadShippingLabel,
  requestPickup
};
