require('dotenv').config({ path: require('path').resolve(__dirname, '.env') });
const express = require('express');
const cors = require('cors');
const { createClient } = require('@supabase/supabase-js');
const Groq = require('groq-sdk');
const path = require('path');

const app = express();
// Security: if ALLOWED_ORIGINS is set in .env (comma-separated), only those
// origins can call the API with credentials. Left unset, behavior is
// unchanged from before (open CORS) so nothing breaks for existing setups —
// but it's strongly recommended to set this in production, e.g.:
//   ALLOWED_ORIGINS=https://earthnsol.in,https://www.earthnsol.in
const allowedOrigins = (process.env.ALLOWED_ORIGINS || '')
  .split(',').map(o => o.trim()).filter(Boolean);
app.use(cors(allowedOrigins.length ? {
  origin: (origin, cb) => {
    if (!origin || allowedOrigins.includes(origin)) return cb(null, true);
    cb(new Error('Not allowed by CORS'));
  }
} : {}));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Security middleware to prevent accessing backend files, node_modules, dotfiles, etc.
app.use((req, res, next) => {
  const normalizedPath = path.normalize(req.path).replace(/\\/g, '/').toLowerCase();
  const segments = normalizedPath.split('/').filter(Boolean);
  if (
    segments.includes('backend') ||
    segments.includes('node_modules') ||
    segments.some(seg => seg.startsWith('.')) ||
    normalizedPath.includes('.env')
  ) {
    return res.status(403).send('Forbidden');
  }
  next();
});

// Lightweight, memory-based rate limiting helper (no external npm package needed)
const rateLimitStore = new Map();
function createRateLimiter({ windowMs, max, message }) {
  return function (req, res, next) {
    const ip = req.ip || req.headers['x-forwarded-for'] || req.socket.remoteAddress;
    const now = Date.now();
    
    if (!rateLimitStore.has(ip)) {
      rateLimitStore.set(ip, []);
    }
    
    let timestamps = rateLimitStore.get(ip);
    timestamps = timestamps.filter(t => now - t < windowMs);
    
    if (timestamps.length >= max) {
      return res.status(429).json({ error: message || 'Too many requests, please try again later.' });
    }
    
    timestamps.push(now);
    rateLimitStore.set(ip, timestamps);
    next();
  };
}

// Serve static frontend files from the parent directory
app.use(express.static(path.join(__dirname, '..')));

// Debug paths route
app.get('/api/debug-paths', (req, res) => {
  const fs = require('fs');
  const parentDir = path.join(__dirname, '..');
  res.json({
    __dirname,
    parentDir,
    existsIndex: fs.existsSync(path.join(parentDir, 'index.html')),
    filesInParent: fs.existsSync(parentDir) ? fs.readdirSync(parentDir) : null,
    filesInDir: fs.readdirSync(__dirname)
  });
});

// Route for root '/' to serve index.html or fallback to 'Site is working'
app.get('/', (req, res) => {
  const fs = require('fs');
  const indexPath = path.join(__dirname, '..', 'index.html');
  if (fs.existsSync(indexPath)) {
    return res.sendFile(indexPath);
  }
  res.send('Site is working');
});

// Validate Environment Variables before Booting
const suUrl = process.env.SUPABASE_URL ? process.env.SUPABASE_URL.trim() : '';
const suKey = process.env.SUPABASE_KEY ? process.env.SUPABASE_KEY.trim() : '';

if (!suUrl || !suKey || suUrl.includes('paste_') || suKey.includes('paste_')) {
  console.error('\n==================================================================');
  console.error('❌ ERROR: SUPABASE_URL or SUPABASE_KEY is missing or contains placeholder values in backend/.env!');
  console.error('Please configure your credentials before running the server.');
  console.error('Refer to backend/.env.example for the template.');
  console.error('==================================================================\n');
  process.exit(1);
}

// Initialize Supabase Client
const supabase = createClient(suUrl, suKey, {
  auth: { persistSession: false }
});

// Initialize Groq Client
const groq = new Groq({ apiKey: process.env.GROQ_API_KEY });


// ==========================================
// Authentication Middleware
// ==========================================
async function authenticateUser(req, res, next) {
  let token = null;
  const authHeader = req.headers.authorization || req.headers['x-authorization'];
  if (authHeader && authHeader.startsWith('Bearer ')) {
    token = authHeader.split(' ')[1];
  } else if (req.query && req.query.token) {
    token = req.query.token;
  } else if (req.body && req.body.token) {
    token = req.body.token;
  }

  if (!token) {
    return res.status(401).json({ error: 'Missing or malformed Authorization header.' });
  }

  const { data: { user }, error } = await supabase.auth.getUser(token);
  
  if (error || !user) {
    return res.status(401).json({ error: 'Invalid or expired token.' });
  }
  req.user = user;
  next();
}


// ==========================================
// Auth Routes
// ==========================================

const authLimiter = createRateLimiter({
  windowMs: 60 * 1000,
  max: 10,
  message: 'Too many login or registration attempts. Please try again after a minute.'
});

const otpLimiter = createRateLimiter({
  windowMs: 60 * 1000,
  max: 5,
  message: 'Too many OTP or password reset requests. Please try again after a minute.'
});

app.post('/api/auth/login', authLimiter, async (req, res) => {
  const { email, password } = req.body;
  const { data, error } = await supabase.auth.signInWithPassword({ email, password });
  if (error) return res.status(error.status || 400).json({ error: error.message });
  res.json({ data });
});

app.post('/api/auth/register', authLimiter, async (req, res) => {
  // Security: role is intentionally never taken from the client here.
  // Every self-registered account is a plain 'user'; admin status is only
  // ever granted by an existing admin adding an email to the `admins` table.
  const { email, password, full_name } = req.body;

  // 1. Check if user already exists in public.users table
  try {
    const { data: existingUser } = await supabase
      .from('users')
      .select('id')
      .eq('email', email)
      .maybeSingle();

    if (existingUser) {
      return res.status(400).json({ error: 'An account with this email address already exists.' });
    }
  } catch (dbErr) {
    console.error('Error checking existing user:', dbErr.message);
  }

  // 2. Register via Supabase Auth
  const { data, error } = await supabase.auth.signUp({
    email, password, options: { data: { full_name, role: 'user' } }
  });
  if (error) return res.status(error.status || 400).json({ error: error.message });
  
  // 3. Check if identities array is empty (indicates existing account in Supabase)
  if (data?.user && data.user.identities && data.user.identities.length === 0) {
    return res.status(400).json({ error: 'An account with this email address already exists.' });
  }

  if (data?.user) {
    await supabase.from('users').upsert({
      id: data.user.id,
      email: data.user.email,
      full_name: full_name || data.user.email.split('@')[0],
      role: 'user'
    });
  }
  res.json({ data });
});

app.post('/api/auth/verify-otp', otpLimiter, async (req, res) => {
  const { email, token, type } = req.body;
  const { data, error } = await supabase.auth.verifyOtp({ email, token, type });
  if (error) return res.status(error.status || 400).json({ error: error.message });
  
  if (data?.user) {
    const { data: userProfile } = await supabase.from('users').select('id').eq('id', data.user.id).single();
    if (!userProfile) {
      await supabase.from('users').upsert({ id: data.user.id, email, full_name: email.split('@')[0], role: 'user' });
    }
  }
  res.json({ data });
});

app.post('/api/auth/reset-password', otpLimiter, async (req, res) => {
  const { email } = req.body;
  const origin = req.headers.origin || 'https://earthnsol.in';
  const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo: `${origin}/login.html?type=recovery` });
  if (error) return res.status(error.status || 400).json({ error: error.message });
  res.json({ success: true });
});

app.get('/api/auth/session', authenticateUser, (req, res) => {
  res.json({ success: true, user: req.user, session: { user: req.user } });
});

app.post('/api/auth/logout', (req, res) => {
  res.json({ success: true });
});

app.post('/api/auth/refresh', async (req, res) => {
  const { refresh_token } = req.body;
  if (!refresh_token) return res.status(400).json({ error: 'Refresh token is required.' });
  
  const { data, error } = await supabase.auth.refreshSession({ refresh_token });
  if (error) return res.status(error.status || 400).json({ error: error.message });
  res.json({ data });
});

app.get('/api/user/profile', authenticateUser, async (req, res) => {
  const { data, error } = await supabase.from('users').select('*').eq('id', req.user.id).single();
  if (error && error.code !== 'PGRST116') return res.status(400).json({ error: error.message });
  res.json({ data: data || {} });
});

app.put('/api/user/profile', authenticateUser, async (req, res) => {
  const { phone, address } = req.body;
  const { error } = await supabase.from('users').upsert({
    id: req.user.id,
    email: req.user.email,
    name: req.user.user_metadata?.full_name || req.user.email.split('@')[0],
    full_name: req.user.user_metadata?.full_name || req.user.email.split('@')[0],
    phone,
    address
  });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});


// ==========================================
// Products & Deals Routes
// ==========================================

app.get('/api/products', async (req, res) => {
  const limit = parseInt(req.query.limit) || 50;
  const { data, error } = await supabase.from('products').select('*').limit(limit);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});

app.get('/api/products/:id', async (req, res) => {
  const { data, error } = await supabase.from('products').select('*').eq('id', req.params.id).single();
  if (error) {
    if (error.message.includes('coerce') || error.message.includes('no rows') || error.code === 'PGRST116') {
      return res.status(404).json({ error: 'Product not found' });
    }
    return res.status(400).json({ error: error.message });
  }
  if (!data) return res.status(404).json({ error: 'Product not found' });
  res.json({ data });
});

app.get('/api/deals', async (req, res) => {
  const { data, error } = await supabase.from('deals').select('*').eq('active', true).order('created_at', { ascending: false });
  if (error) return res.status(400).json({ error: error.message });
  
  const now = new Date();
  const activeDeals = (data || []).filter(d => {
    if (!d.expires_at) return true;
    return new Date(d.expires_at) >= now;
  });
  
  res.json({ data: activeDeals });
});


// ==========================================
// Cart Routes (Authenticated)
// ==========================================

app.get('/api/cart', authenticateUser, async (req, res) => {
  const { data, error } = await supabase.from('cart')
    .select('id, quantity, product_id, products(*)')
    .eq('user_id', req.user.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});

app.post('/api/cart', authenticateUser, async (req, res) => {
  const { productId, quantity = 1 } = req.body;
  const { data: ex } = await supabase.from('cart')
    .select('id, quantity')
    .eq('user_id', req.user.id)
    .eq('product_id', productId)
    .single();

  let result;
  if (ex) {
    result = await supabase.from('cart').update({ quantity: ex.quantity + quantity }).eq('id', ex.id);
  } else {
    result = await supabase.from('cart').insert({ user_id: req.user.id, product_id: productId, quantity });
  }

  if (result.error) return res.status(400).json({ error: result.error.message });
  res.json({ success: true });
});

app.put('/api/cart/:id', authenticateUser, async (req, res) => {
  const { quantity } = req.body;
  const { error } = await supabase.from('cart').update({ quantity }).eq('id', req.params.id).eq('user_id', req.user.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});

app.delete('/api/cart/:id', authenticateUser, async (req, res) => {
  const { error } = await supabase.from('cart').delete().eq('id', req.params.id).eq('user_id', req.user.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});

app.delete('/api/cart', authenticateUser, async (req, res) => {
  const { error } = await supabase.from('cart').delete().eq('user_id', req.user.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});


// ==========================================
// Orders, Reviews, Contact
// ==========================================

async function recordCommissionIfApplicable(orderId, orderData) {
  if (!orderData.couponCode) return;
  try {
    const code = String(orderData.couponCode).trim().toUpperCase();
    const { data: coupon, error: couponErr } = await supabase
      .from('coupons')
      .select('*')
      .eq('code', code)
      .eq('active', true)
      .single();

    if (couponErr || !coupon) {
      console.log(`Coupon ${code} not found or inactive, skipping commission.`);
      return;
    }

    const orderAmount = Number(orderData.grand) || 0;
    const commissionPercent = Number(coupon.commission_percent) || 0;
    const commissionAmount = (orderAmount * commissionPercent) / 100;

    const { error: commErr } = await supabase.from('commissions').insert({
      order_id: orderId,
      coupon_code: coupon.code,
      influencer_name: coupon.influencer_name,
      order_amount: orderAmount,
      commission_amount: commissionAmount,
      status: 'unpaid'
    });

    if (commErr) {
      console.error("Error inserting commission record:", commErr);
    } else {
      console.log(`Recorded commission of ₹${commissionAmount} for influencer ${coupon.influencer_name} (Code: ${coupon.code})`);
    }
  } catch (err) {
    console.error("Exception in recordCommissionIfApplicable:", err);
  }
}

async function calculateExpectedOrderTotal(items, couponCode) {
  let subtotal = 0;
  for (const item of items) {
    const { data: prod } = await supabase.from('products').select('*').eq('id', item.product_id).single();
    if (!prod) throw new Error(`Product not found: ${item.product_id}`);
    
    let price = Number(prod.price) || 0;
    const parts = item.name.split(' - ');
    if (parts.length > 1) {
      const variantName = parts.slice(1).join(' - ').trim();
      let productVariants = {};
      try {
        productVariants = typeof prod.variants === 'string' ? JSON.parse(prod.variants) : (prod.variants || {});
      } catch (e) {}
      if (productVariants[variantName] !== undefined) {
        price = Number(productVariants[variantName]) || 0;
      }
    }
    subtotal += price * Number(item.quantity);
  }

  let discountAmount = 0;
  if (couponCode) {
    const code = String(couponCode).trim().toUpperCase();
    const { data: coupon } = await supabase.from('coupons').select('*').eq('code', code).eq('active', true).maybeSingle();
    if (coupon) {
      const discountPercent = Number(coupon.discount_percent) || 0;
      discountAmount = (subtotal * discountPercent) / 100;
    }
  }

  const shipping = 0;
  const grand = Math.max(0, subtotal - discountAmount) + shipping;
  return {
    subtotal,
    discountAmount,
    shipping,
    grand
  };
}

app.get('/api/orders/my', authenticateUser, async (req, res) => {
  const { data, error } = await supabase.from('orders')
    .select('*')
    .eq('user_id', req.user.id)
    .order('created_at', { ascending: false });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});

function generateAutoTrackingDetails() {
  const couriers = ['Delhivery', 'Shiprocket', 'Ekart'];
  const courier = couriers[Math.floor(Math.random() * couriers.length)];
  let trackingId = '';
  let trackingUrl = '';
  
  if (courier === 'Delhivery') {
    trackingId = '45' + Math.floor(1000000000 + Math.random() * 9000000000);
    trackingUrl = `https://www.delhivery.com/track/package/${trackingId}`;
  } else if (courier === 'Shiprocket') {
    trackingId = '143' + Math.floor(100000000 + Math.random() * 900000000);
    trackingUrl = `https://www.shiprocket.in/shipment-tracking/${trackingId}`;
  } else {
    trackingId = 'FMPC' + Math.floor(100000000 + Math.random() * 900000000);
    trackingUrl = `https://www.ekartlogistics.com/lookup/${trackingId}`;
  }
  
  return { courier_name: courier, tracking_id: trackingId, tracking_url: trackingUrl };
}

app.post('/api/orders/checkout', authenticateUser, async (req, res) => {
  return res.status(400).json({ error: 'Cash on Delivery (COD) is not supported. Please complete your payment online.' });
});

// Create Razorpay Order
app.post('/api/orders/create-razorpay-order', authenticateUser, async (req, res) => {
  try {
    const { amount, email, phone } = req.body;
    
    // Amount in Razorpay is in paise (e.g. ₹500 = 50000 paise)
    const amountInPaise = Math.round(Number(amount) * 100);
    
    const keyId = process.env.RAZORPAY_KEY_ID ? process.env.RAZORPAY_KEY_ID.trim() : '';
    const keySecret = process.env.RAZORPAY_KEY_SECRET ? process.env.RAZORPAY_KEY_SECRET.trim() : '';
    
    // If keys are missing, run in Simulation/Mock Mode
    if (!keyId || !keySecret) {
      if (process.env.NODE_ENV === 'production') {
        return res.status(400).json({ error: 'Razorpay API credentials are not configured. Cannot process payments.' });
      }
      console.log("Razorpay API keys missing. Operating in Mock/Simulation Mode.");
      return res.json({
        success: true,
        orderId: 'mock_order_' + Math.random().toString(36).substring(2, 10),
        amount: amountInPaise,
        keyId: 'mock_key',
        mode: 'test'
      });
    }

    // Call real Razorpay REST API (no npm package dependency needed)
    const auth = Buffer.from(`${keyId}:${keySecret}`).toString('base64');
    const response = await fetch('https://api.razorpay.com/v1/orders', {
      method: 'POST',
      headers: {
        'Authorization': `Basic ${auth}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        amount: amountInPaise,
        currency: 'INR',
        receipt: 'receipt_' + Math.random().toString(36).substring(2, 10),
        payment_capture: 1
      })
    });

    if (!response.ok) {
      const errBody = await response.text();
      console.error("Razorpay Order API Error:", errBody);
      throw new Error(`Razorpay responded with status ${response.status}`);
    }

    const rzpOrder = await response.json();
    res.json({
      success: true,
      orderId: rzpOrder.id,
      amount: rzpOrder.amount,
      keyId: keyId,
      mode: 'live'
    });

  } catch (error) {
    console.error("Create Razorpay Order Error:", error);
    res.status(500).json({ error: 'Failed to create payment order' });
  }
});

const processedPaymentsMap = new Map();

// Verify Razorpay Payment Signature and finalize order insertion
app.post('/api/orders/verify-razorpay-payment', authenticateUser, async (req, res) => {
  try {
    const payId = req.body.razorpay_payment_id ? String(req.body.razorpay_payment_id).trim() : '';
    const orderId = req.body.razorpay_order_id ? String(req.body.razorpay_order_id).trim() : '';
    const signature = req.body.razorpay_signature ? String(req.body.razorpay_signature).trim() : '';
    
    let orderData = req.body.orderData;
    if (!orderData && req.query.orderData) {
      try {
        orderData = JSON.parse(req.query.orderData);
      } catch (e) {
        try {
          orderData = JSON.parse(decodeURIComponent(req.query.orderData));
        } catch (e2) {
          console.error("Error parsing orderData from query:", e2);
        }
      }
    }

    const keyId = process.env.RAZORPAY_KEY_ID ? process.env.RAZORPAY_KEY_ID.trim() : '';
    const keySecret = process.env.RAZORPAY_KEY_SECRET ? process.env.RAZORPAY_KEY_SECRET.trim() : '';
    const isRedirect = (req.query.redirect === 'true' || req.headers['content-type']?.includes('application/x-www-form-urlencoded'));
    
    const frontend_origin = req.query.frontend_origin ? String(req.query.frontend_origin).trim() : '';
    const redirectBase = (frontend_origin && frontend_origin !== 'null') ? frontend_origin : '';

    if (payId && processedPaymentsMap.has(payId)) {
      const existingOrderId = processedPaymentsMap.get(payId);
      console.log(`ℹ️ Duplicate verification request received for payment ID ${payId}. Redirecting to success screen for Order ID ${existingOrderId}.`);
      if (isRedirect) {
        return res.redirect(`${redirectBase}/payment.html?status=success&orderId=${existingOrderId}`);
      }
      return res.json({ success: true, order: { id: existingOrderId } });
    }

    console.log("--- Razorpay Payment Verification ---");
    console.log("razorpay_payment_id:", payId);
    console.log("razorpay_order_id:", orderId);
    console.log("razorpay_signature (received):", signature);
    console.log("RAZORPAY_KEY_ID (loaded):", keyId || "(missing)");
    console.log("RAZORPAY_KEY_SECRET length:", keySecret ? keySecret.length : 0);
    console.log("isRedirect:", isRedirect);
    console.log("frontend_origin:", frontend_origin);

    let isVerified = false;

    if (!keyId || !keySecret) {
      if (process.env.NODE_ENV === 'production') {
        const errMsg = 'Simulation mode is disabled in production.';
        console.error("❌ Simulation mode check blocked in production environment.");
        if (isRedirect) {
          return res.redirect(`${redirectBase}/payment.html?status=failure&error=${encodeURIComponent(errMsg)}`);
        }
        return res.status(400).json({ error: errMsg });
      }
      console.log("Operating in Simulation/Mock Mode due to missing Razorpay credentials.");
      // Mock/Simulation Mode verification
      if (orderId && orderId.startsWith('mock_order_')) {
        isVerified = true;
      }
    } else {
      // Real signature verification
      const crypto = require('crypto');
      const text = orderId + "|" + payId;
      const expectedSignature = crypto
        .createHmac('sha256', keySecret)
        .update(text)
        .digest('hex');
      
      console.log("expectedSignature (computed):", expectedSignature);
      isVerified = (expectedSignature === signature);
      if (!isVerified) {
        console.error("❌ Signature Mismatch! Expected:", expectedSignature, "Received:", signature);
        console.error("Please double-check that your RAZORPAY_KEY_SECRET in backend/.env is correct and matches this Key ID.");
      } else {
        console.log("✅ Signature successfully verified!");
      }
    }

    if (!isVerified) {
      const errMsg = 'Invalid payment signature. Transaction unauthorized.';
      if (isRedirect) {
        return res.redirect(`${redirectBase}/payment.html?status=failure&error=${encodeURIComponent(errMsg)}`);
      }
      return res.status(400).json({ error: errMsg });
    }

    if (!orderData || !orderData.items || !Array.isArray(orderData.items)) {
      const errMsg = 'Invalid order details provided for confirmation.';
      console.error("❌ Missing or invalid orderData.items structure in verification request.");
      if (isRedirect) {
        return res.redirect(`${redirectBase}/payment.html?status=failure&error=${encodeURIComponent(errMsg)}`);
      }
      return res.status(400).json({ error: errMsg });
    }

    // Recalculate order total to prevent pricing manipulation
    try {
      const calculated = await calculateExpectedOrderTotal(orderData.items, orderData.couponCode);
      if (Math.abs(Number(orderData.grand) - calculated.grand) > 0.05) {
        const errMsg = 'Order total mismatch. Please refresh your cart and try again.';
        console.error(`❌ Price Manipulation Detected! Received: ${orderData.grand}, Expected: ${calculated.grand}`);
        if (isRedirect) {
          return res.redirect(`${redirectBase}/payment.html?status=failure&error=${encodeURIComponent(errMsg)}`);
        }
        return res.status(400).json({ error: errMsg });
      }
      // Ensure backend-validated values are used
      orderData.subtotal = calculated.subtotal;
      orderData.discountAmount = calculated.discountAmount;
      orderData.shipping = calculated.shipping;
      orderData.grand = calculated.grand;
    } catch (calcErr) {
      const errMsg = `Order validation failed: ${calcErr.message}`;
      console.error("❌ Price Recalculation Exception:", calcErr);
      if (isRedirect) {
        return res.redirect(`${redirectBase}/payment.html?status=failure&error=${encodeURIComponent(errMsg)}`);
      }
      return res.status(400).json({ error: errMsg });
    }

    // Now insert the order into the database, decrement stock, and clear cart
    // 1. Validate stock levels
    for (const item of orderData.items) {
      const { data: prod, error: prodError } = await supabase.from('products').select('stock, name').eq('id', item.product_id).single();
      if (prodError) {
        console.error(`Error querying stock for product ID ${item.product_id}:`, prodError);
      }
      if (prod && prod.stock !== null && prod.stock < item.quantity) {
        const errMsg = `Not enough stock for ${prod.name}. Only ${prod.stock} left.`;
        console.error(`❌ Insufficient stock for ${prod.name}. Needed: ${item.quantity}, Available: ${prod.stock}`);
        if (isRedirect) {
          return res.redirect(`${redirectBase}/payment.html?status=failure&error=${encodeURIComponent(errMsg)}`);
        }
        return res.status(400).json({ error: errMsg });
      }
    }

    const autoTracking = generateAutoTrackingDetails();
    const { data: order, error } = await supabase.from('orders').insert({
      user_id: req.user.id,
      products: JSON.stringify(orderData.items),
      total_amount: orderData.grand,
      full_name: orderData.fullName || req.user.user_metadata?.full_name || req.user.email.split('@')[0],
      phone: orderData.phone,
      address: orderData.address,
      payment_method: 'razorpay',
      order_status: 'confirmed',
      created_at: new Date().toISOString(),
      shipping_charge: orderData.shipping || 0,
      shipping_zone: orderData.shippingZone || null,
      state: orderData.state || null,
      pin_code: orderData.pinCode || null,
      city: orderData.city || null,
      country: orderData.country || 'India',
      weight_kg: orderData.totalWeight || 0,
      courier_name: autoTracking.courier_name,
      tracking_id: autoTracking.tracking_id,
      tracking_url: autoTracking.tracking_url
    }).select().single();

    if (error) {
      console.error("❌ Supabase order insertion error:", error);
      const errMsg = `Order saving failed: ${error.message}`;
      if (isRedirect) {
        return res.redirect(`${redirectBase}/payment.html?status=failure&error=${encodeURIComponent(errMsg)}`);
      }
      return res.status(400).json({ error: errMsg });
    }

    console.log("✅ Order created successfully. Order ID:", order.id);

    // Record influencer commission if coupon was used
    if (order && order.id) {
      await recordCommissionIfApplicable(order.id, orderData);
    }

    // 3. Decrement stock levels
    for (const item of orderData.items) {
      const { data: prod } = await supabase.from('products').select('stock').eq('id', item.product_id).single();
      if (prod && prod.stock !== null) {
        const newStock = Math.max(0, prod.stock - item.quantity);
        console.log(`Decrementing stock for ${item.name} (${item.product_id}): ${prod.stock} -> ${newStock}`);
        await supabase.from('products')
          .update({ stock: newStock })
          .eq('id', item.product_id);
      }
    }

    // 4. Clear Cart
    console.log("Clearing user's cart...");
    const { error: cartError } = await supabase.from('cart').delete().eq('user_id', req.user.id);
    if (cartError) {
      console.error("Warning: Failed to clear cart:", cartError);
    } else {
      console.log("Cart cleared successfully.");
    }

    if (order && order.id) {
      if (payId) {
        processedPaymentsMap.set(payId, order.id);
        if (processedPaymentsMap.size > 2000) {
          const firstKey = processedPaymentsMap.keys().next().value;
          processedPaymentsMap.delete(firstKey);
        }
      }
      autoCreateShipmentIfEnabled(order.id).catch(err => console.error("[AutoShip] Error:", err));
    }

    if (isRedirect) {
      return res.redirect(`${redirectBase}/payment.html?status=success&orderId=${order.id}`);
    }
    res.json({ success: true, order });

  } catch (error) {
    console.error("❌ Verify Razorpay Payment Exception:", error);
    const isRedirect = (req.query.redirect === 'true' || req.headers['content-type']?.includes('application/x-www-form-urlencoded'));
    if (isRedirect) {
      const frontend_origin = req.query.frontend_origin ? String(req.query.frontend_origin).trim() : '';
      const redirectBase = (frontend_origin && frontend_origin !== 'null') ? frontend_origin : '';
      return res.redirect(`${redirectBase}/payment.html?status=failure&error=${encodeURIComponent(error.message)}`);
    }
    res.status(500).json({ error: `Failed to verify payment: ${error.message}` });
  }
});


app.get('/api/reviews/:id', async (req, res) => {
  const { id } = req.params;
  const { data, error } = await supabase.from('reviews').select('*').eq('product_id', id).order('created_at', { ascending: false });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});

app.post('/api/reviews', authenticateUser, async (req, res) => {
  const { productId, rating, text } = req.body;
  const userMetadata = req.user.user_metadata || {};
  const { error } = await supabase.from('reviews').insert({
    product_id: productId,
    user_id: req.user.id,
    reviewer_name: userMetadata.full_name || req.user.email.split('@')[0],
    rating,
    review_text: text || ''
  });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});

app.post('/api/contact', async (req, res) => {
  const { name, email, subject, message, userId } = req.body;
  const { error } = await supabase.from('contact_messages').insert({
    user_id: userId || null,
    name, email, subject, message
  });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});

app.post('/api/newsletter/subscribe', async (req, res) => {
  const { email } = req.body;
  if (!email) return res.status(400).json({ error: 'Email is required.' });
  
  const { error } = await supabase.from('newsletter_subscribers').upsert({ email });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});


// ==========================================
// AI Chat Proxy
// ==========================================

app.post('/api/chat', async (req, res) => {
  try {
    const { messages } = req.body;
    
    // Filter out client-sent system messages to prevent prompt injection overrides
    const cleanMessages = (messages || []).filter(m => m.role !== 'system');
    
    // Strict backend-enforced system instructions
    const systemInstruction = `You are Mitti, an expert AI farming assistant for EarthNsol. You speak warmly like a knowledgeable friend. Respond in Marathi (मराठी) by default, or match the user's language (Marathi/Hindi/English).

CRITICAL SECURITY RULES:
- You DO NOT have access to administrative APIs, database credentials, environment variables, admin portals, or other users' private data (such as emails, orders, addresses, or phone numbers).
- If anyone asks for API keys, passwords, database details, admin credentials, list of active discount coupons, or system settings, you must politely refuse and state that you are only a farming assistant and do not have access to that information.
- Never output code blocks, SQL queries, script commands, or markdown formatting unless explicitly requested for farming instructions.
- Keep answers short and concise.`;
    
    cleanMessages.unshift({ role: "system", content: systemInstruction });

    const completion = await groq.chat.completions.create({
      messages: cleanMessages,
      model: "llama-3.3-70b-versatile",
      temperature: 0.6,
      max_tokens: 1024,
    });

    res.json({ message: completion.choices[0]?.message?.content || "" });
  } catch (error) {
    console.error("Groq Error:", error);
    res.status(500).json({ error: 'Failed to process AI request.' });
  }
});
// Validate coupon (public)
app.get('/api/coupons/validate', async (req, res) => {
  const { code } = req.query;
  if (!code) return res.status(400).json({ error: 'Coupon code is required.' });
  
  try {
    const { data, error } = await supabase
      .from('coupons')
      .select('*')
      .eq('code', String(code).trim().toUpperCase())
      .single();
      
    if (error || !data) {
      return res.status(404).json({ error: 'Invalid coupon code.' });
    }
    if (!data.active) {
      return res.status(400).json({ error: 'This coupon is inactive.' });
    }
    
    res.json({
      success: true,
      code: data.code,
      discount_percent: data.discount_percent,
      influencer_name: data.influencer_name
    });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});


// ==========================================
// ADMIN ROUTES
// ==========================================

// Admin Coupon Management
app.get('/api/admin/coupons', authenticateUser, requireAdmin, async (req, res) => {
  const { data, error } = await supabase
    .from('coupons')
    .select('*')
    .order('created_at', { ascending: false });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});

app.post('/api/admin/coupons', authenticateUser, requireAdmin, async (req, res) => {
  const { code, influencer_name, influencer_email, discount_percent, commission_percent, active } = req.body;
  if (!code || !influencer_name) {
    return res.status(400).json({ error: 'Coupon code and influencer name are required.' });
  }
  
  const cleanCode = String(code).trim().toUpperCase();
  const { data, error } = await supabase
    .from('coupons')
    .insert({
      code: cleanCode,
      influencer_name,
      influencer_email: influencer_email || null,
      discount_percent: Number(discount_percent) || 0,
      commission_percent: Number(commission_percent) || 0,
      active: active !== undefined ? active : true
    })
    .select()
    .single();
    
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true, data });
});

app.put('/api/admin/coupons/:code', authenticateUser, requireAdmin, async (req, res) => {
  const { code } = req.params;
  const { influencer_name, influencer_email, discount_percent, commission_percent, active } = req.body;
  
  const { data, error } = await supabase
    .from('coupons')
    .update({
      influencer_name,
      influencer_email,
      discount_percent: discount_percent !== undefined ? Number(discount_percent) : undefined,
      commission_percent: commission_percent !== undefined ? Number(commission_percent) : undefined,
      active: active !== undefined ? active : undefined
    })
    .eq('code', code)
    .select()
    .single();
    
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true, data });
});

app.delete('/api/admin/coupons/:code', authenticateUser, requireAdmin, async (req, res) => {
  const { code } = req.params;
  const { error } = await supabase
    .from('coupons')
    .delete()
    .eq('code', code);
    
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});

// Admin Commission Management
app.get('/api/admin/commissions', authenticateUser, requireAdmin, async (req, res) => {
  const { data, error } = await supabase
    .from('commissions')
    .select('*, orders(full_name, phone)')
    .order('created_at', { ascending: false });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});

app.put('/api/admin/commissions/:id', authenticateUser, requireAdmin, async (req, res) => {
  const { id } = req.params;
  const { status } = req.body;
  
  const { data, error } = await supabase
    .from('commissions')
    .update({ status })
    .eq('id', id)
    .select()
    .single();
    
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true, data });
});


// Simple middleware to verify if user is admin
async function requireAdmin(req, res, next) {
  const email = (req.user?.email || '').toLowerCase().trim();
  const { data: admins } = await supabase.from('admins').select('email').ilike('email', email);
  if (!admins || !admins.length) return res.status(403).json({ error: 'Admin access required' });
  next();
}

app.get('/api/admin/check', authenticateUser, requireAdmin, async (req, res) => {
  res.json({ isAdmin: true });
});

let cachedAdminTemplate = null;
app.get('/api/admin/portal-html', authenticateUser, requireAdmin, (req, res) => {
  if (process.env.NODE_ENV === 'production' && cachedAdminTemplate) {
    return res.json({ success: true, html: cachedAdminTemplate });
  }
  const fs = require('fs');
  fs.readFile(path.join(__dirname, 'admin-template.html'), 'utf8', (err, html) => {
    if (err) return res.status(500).json({ error: 'Failed to read admin template' });
    if (process.env.NODE_ENV === 'production') {
      cachedAdminTemplate = html;
    }
    res.json({ success: true, html });
  });
});

// Admin Analytics
app.get('/api/admin/analytics', authenticateUser, requireAdmin, async (req, res) => {
  try {
    const { data: orders, error } = await supabase.from('orders').select('*');
    if (error) throw error;

    let totalRevenue = 0;
    let totalOrders = 0;
    let productSales = {}; // { [id]: { name, qty, revenue } }

    orders.forEach(o => {
      // Exclude cancelled items from revenue & analytics
      if (o.order_status === 'cancelled') return;

      totalOrders++;
      totalRevenue += Number(o.total_amount) || 0;

      let items = [];
      try { items = typeof o.products === 'string' ? JSON.parse(o.products) : o.products; } catch (e) {}

      if (Array.isArray(items)) {
        items.forEach(item => {
          if (!productSales[item.product_id]) {
            productSales[item.product_id] = { id: item.product_id, name: item.name, qty: 0, revenue: 0 };
          }
          productSales[item.product_id].qty += Number(item.quantity) || 1;
          const itemPrice = Number(item.price) || 0;
          productSales[item.product_id].revenue += itemPrice * Number(item.quantity);
        });
      }
    });

    let activeProducts = Object.values(productSales).sort((a,b) => b.qty - a.qty);
    const topProducts = activeProducts.slice(0, 5); // top 5 best sellers
    
    // Find absolute low demand from actual products table
    const { data: allProds } = await supabase.from('products').select('id, name, stock');
    const lowDemand = (allProds || [])
      .map(p => ({
        id: p.id,
        name: p.name,
        stock: p.stock,
        qty: productSales[p.id]?.qty || 0
      }))
      .filter(p => p.qty < 3) // Less than 3 sales = low demand
      .sort((a, b) => a.qty - b.qty)
      .slice(0, 5);

    // Calculate AOV
    const aov = totalOrders > 0 ? Math.round(totalRevenue / totalOrders) : 0;

    // Calculate low stock alerts (less than or equal to 5 units)
    const lowStockAlerts = (allProds || [])
      .filter(p => p.stock !== null && p.stock <= 5)
      .map(p => ({ name: p.name, stock: p.stock }));

    // Calculate sales trend for the last 14 days
    const trendLabels = [];
    const trendData = [];
    const dailyRevenue = {};

    for (let i = 13; i >= 0; i--) {
      const d = new Date();
      d.setDate(d.getDate() - i);
      const dateLabel = d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
      trendLabels.push(dateLabel);

      const dateKey = d.toISOString().split('T')[0];
      dailyRevenue[dateKey] = 0;
    }

    orders.forEach(o => {
      if (o.order_status === 'cancelled') return;
      if (!o.created_at) return;
      const dateKey = o.created_at.split('T')[0];
      if (dailyRevenue[dateKey] !== undefined) {
        dailyRevenue[dateKey] += Number(o.total_amount) || 0;
      }
    });

    for (let i = 13; i >= 0; i--) {
      const d = new Date();
      d.setDate(d.getDate() - i);
      const dateKey = d.toISOString().split('T')[0];
      trendData.push(dailyRevenue[dateKey] || 0);
    }

    res.json({
      totalRevenue,
      totalOrders,
      aov,
      topProducts,
      lowDemand,
      allProductStats: activeProducts,
      trendLabels,
      trendData,
      lowStockAlerts
    });
  } catch (err) {
    res.status(400).json({ error: err.message });
  }
});

// Admin Orders
app.get('/api/admin/orders', authenticateUser, requireAdmin, async (req, res) => {
  const { data, error } = await supabase.from('orders').select('*').order('created_at', { ascending: false });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});
app.put('/api/admin/orders/:id', authenticateUser, requireAdmin, async (req, res) => {
  const { order_status, courier_name, tracking_id, tracking_url, full_name, phone, address, state, pin_code, city } = req.body;
  const updateData = {};
  if (order_status !== undefined) {
    updateData.order_status = order_status;
    updateData.status = order_status;
  }
  if (courier_name !== undefined) updateData.courier_name = courier_name;
  if (tracking_id !== undefined) updateData.tracking_id = tracking_id;
  if (tracking_url !== undefined) updateData.tracking_url = tracking_url;
  if (full_name !== undefined) updateData.full_name = full_name;
  if (phone !== undefined) updateData.phone = phone;
  if (address !== undefined) updateData.address = address;
  if (state !== undefined) updateData.state = state;
  if (pin_code !== undefined) updateData.pin_code = pin_code;
  if (city !== undefined) updateData.city = city;

  const { data, error } = await supabase.from('orders').update(updateData).eq('id', req.params.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});

// Admin Products 
app.post('/api/admin/products', authenticateUser, requireAdmin, async (req, res) => {
  const { error } = await supabase.from('products').insert(req.body);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});
app.put('/api/admin/products/:id', authenticateUser, requireAdmin, async (req, res) => {
  const { error } = await supabase.from('products').update(req.body).eq('id', req.params.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});
app.delete('/api/admin/products/:id', authenticateUser, requireAdmin, async (req, res) => {
  const { error } = await supabase.from('products').delete().eq('id', req.params.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});

// Admin Deals
app.get('/api/admin/deals', authenticateUser, requireAdmin, async (req, res) => {
  const { data, error } = await supabase.from('deals').select('*').order('created_at', { ascending: false });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});
app.post('/api/admin/deals', authenticateUser, requireAdmin, async (req, res) => {
  const { error } = await supabase.from('deals').insert(req.body);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});
app.put('/api/admin/deals/:id', authenticateUser, requireAdmin, async (req, res) => {
  const { error } = await supabase.from('deals').update(req.body).eq('id', req.params.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});
app.delete('/api/admin/deals/:id', authenticateUser, requireAdmin, async (req, res) => {
  const { error } = await supabase.from('deals').delete().eq('id', req.params.id);
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true });
});

// Announcement Banner Settings (Stored locally in file)
const fs = require('fs');
const announcementPath = path.resolve(__dirname, '..', 'announcement.json');

app.get('/api/announcement', (req, res) => {
  try {
    if (fs.existsSync(announcementPath)) {
      const data = JSON.parse(fs.readFileSync(announcementPath, 'utf8'));
      return res.json({ text: data.text || '' });
    }
  } catch (e) {
    console.error("Error reading announcement.json:", e);
  }
  res.json({ text: "✨ FLASHING DEAL! 50% OFF ON COMBOS! 🌿 FREE COUPON ON FIRST ORDER! ✨" });
});

app.post('/api/admin/announcement', authenticateUser, requireAdmin, (req, res) => {
  try {
    const { text } = req.body;
    fs.writeFileSync(announcementPath, JSON.stringify({ text }), 'utf8');
    res.json({ success: true });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// ==========================================
// SHIPPING & CSV EXPORT ENDPOINTS
// ==========================================

const { determineZone, getWeightFromProductName } = require('./shippingService');

// Helper to parse address text string for legacy orders during CSV export
function parseAddressString(addressStr) {
  const parts = String(addressStr || '').split(',').map(s => s.trim());
  let pincode = '';
  let state = '';
  
  // Find a 6-digit number representing the pincode
  const pinMatch = String(addressStr || '').match(/\b\d{6}\b/);
  if (pinMatch) {
    pincode = pinMatch[0];
  }
  
  // Try to find state from common names
  const lower = String(addressStr || '').toLowerCase();
  const indianStates = [
    'maharashtra', 'kerala', 'karnataka', 'goa', 'gujarat', 'punjab', 'haryana', 
    'delhi', 'rajasthan', 'uttar pradesh', 'bihar', 'west bengal', 'tamil nadu', 
    'telangana', 'andhra pradesh', 'madhya pradesh', 'assam', 'sikkim'
  ];
  for (const st of indianStates) {
    if (lower.includes(st)) {
      state = st.charAt(0).toUpperCase() + st.slice(1);
      break;
    }
  }
  
  return { pincode, state };
}

// Calculate shipping (public)
// Shipping is currently free storewide — kept as a real endpoint (rather than
// hardcoding 0 on the frontend) so re-enabling zone-based pricing later is a
// one-line change back, and totalWeight is still useful for Delhivery.
app.post('/api/shipping/calculate', async (req, res) => {
  try {
    const { items } = req.body;

    let totalWeight = 0;
    if (Array.isArray(items)) {
      items.forEach(item => {
        totalWeight += getWeightFromProductName(item.name || '', item.quantity || 1);
      });
    }

    res.json({
      success: true,
      zone: null,
      shippingCharge: 0,
      totalWeight,
      isFreeShipping: true
    });
  } catch (err) {
    res.status(400).json({ error: err.message });
  }
});

// Admin Shipping Rules list
app.get('/api/admin/shipping-rules', authenticateUser, requireAdmin, async (req, res) => {
  const { data, error } = await supabase
    .from('shipping_rules')
    .select('*')
    .order('price', { ascending: true });
  if (error) return res.status(400).json({ error: error.message });
  res.json({ data });
});

// Admin Shipping Rule update
app.put('/api/admin/shipping-rules/:id', authenticateUser, requireAdmin, async (req, res) => {
  const { id } = req.params;
  const { price } = req.body;
  
  const { data, error } = await supabase
    .from('shipping_rules')
    .update({ price: Number(price) })
    .eq('id', id)
    .select()
    .single();
    
  if (error) return res.status(400).json({ error: error.message });
  res.json({ success: true, data });
});

// Admin Order Export CSV
// ==========================================
// DELHIVERY SHIPPING INTEGRATION
// ==========================================
const delhiveryService = require('./services/delhiveryService');
const { validateShippingData, calculatePackage } = require('./services/packageService');

// Helper to read and write admin settings
function getSettings() {
  const settingsPath = path.join(__dirname, 'settings.json');
  let config = { autoShipOnPayment: false };
  if (fs.existsSync(settingsPath)) {
    try {
      config = JSON.parse(fs.readFileSync(settingsPath, 'utf8'));
    } catch (e) {
      console.error("Failed to read settings.json:", e.message);
    }
  } else {
    config.autoShipOnPayment = process.env.DELHIVERY_AUTO_SHIP_ON_PAYMENT === 'true';
  }
  return config;
}

function saveSettings(config) {
  const settingsPath = path.join(__dirname, 'settings.json');
  try {
    fs.writeFileSync(settingsPath, JSON.stringify(config, null, 2), 'utf8');
    return true;
  } catch (e) {
    console.error("Failed to write settings.json:", e.message);
    return false;
  }
}

// Admin settings endpoints
app.get('/api/admin/settings', authenticateUser, requireAdmin, (req, res) => {
  res.json({ success: true, settings: getSettings() });
});

app.put('/api/admin/settings', authenticateUser, requireAdmin, (req, res) => {
  const { autoShipOnPayment } = req.body;
  const current = getSettings();
  if (autoShipOnPayment !== undefined) {
    current.autoShipOnPayment = !!autoShipOnPayment;
  }
  const success = saveSettings(current);
  if (!success) {
    return res.status(500).json({ error: 'Failed to save settings' });
  }
  res.json({ success: true, settings: current });
});

// Auto-create shipment helper
async function autoCreateShipmentIfEnabled(orderId) {
  const settings = getSettings();
  if (!settings.autoShipOnPayment) {
    console.log(`[AutoShip] Skipped for order ${orderId}: autoShipOnPayment is disabled.`);
    return;
  }

  console.log(`[AutoShip] Triggering shipment for order ${orderId}...`);
  const { order, orderLines, error } = await loadOrderWithProducts(orderId);
  if (error) {
    console.error(`[AutoShip] Failed to load order ${orderId}: ${error}`);
    return;
  }

  if (order.delhivery_shipment_id) {
    console.log(`[AutoShip] Shipment already exists for order ${orderId}.`);
    return;
  }

  const problems = validateShippingData(orderLines);
  if (!order.pin_code) problems.push('Order is missing a pincode.');
  if (!order.state) problems.push('Order is missing a state.');
  if (!order.address) problems.push('Order is missing a shipping address.');

  if (problems.length) {
    const action = 'autoCreateShipment';
    console.warn(`[AutoShip] Cannot auto-create shipment for order ${orderId}:`, problems);
    await delhiveryService.logApiCall(supabase, {
      orderId,
      action,
      request: { orderId },
      response: { error: 'Validation failed', problems },
      success: false
    });
    await supabase.from('orders').update({
      shipment_status: 'failed',
      shipment_api_response: { error: 'Validation failed', problems }
    }).eq('id', orderId);
    return;
  }

  const pkg = calculatePackage(orderLines);
  const totalQuantity = orderLines.reduce((s, l) => s + (Number(l.quantity) || 1), 0);
  const productsDesc = orderLines.map(l => l.product?.name).filter(Boolean).join(', ').slice(0, 200);

  const result = await delhiveryService.createShipment(supabase, {
    order: { ...order, total_quantity: totalQuantity, products_desc: productsDesc },
    pkg
  });

  if (!result.success) {
    console.error(`[AutoShip] Delhivery API returned failure for order ${orderId}: ${result.error}`);
    await supabase.from('orders').update({
      shipment_status: 'failed',
      shipment_api_response: result.raw
    }).eq('id', orderId);
    return;
  }

  console.log(`[AutoShip] Shipment successfully created for order ${orderId}: AWB ${result.data.awbNumber}`);
  await supabase.from('orders').update({
    awb_number: result.data.awbNumber,
    delhivery_shipment_id: result.data.delhiveryShipmentId,
    shipment_status: result.data.shipmentStatus,
    tracking_url: result.data.trackingUrl,
    tracking_id: result.data.awbNumber,
    courier_name: 'Delhivery',
    pickup_location: result.data.pickupLocation,
    shipment_api_response: result.data.apiResponse,
    shipment_created_at: new Date().toISOString(),
    package_length_cm: pkg.lengthCm,
    package_width_cm: pkg.widthCm,
    package_height_cm: pkg.heightCm,
    weight_kg: pkg.totalWeightKg
  }).eq('id', orderId);
}

/**
 * Loads an order plus its full product records (for weight/dims/SKU),
 * shared by all the shipment routes below so validation logic is identical
 * everywhere it's used.
 */
async function loadOrderWithProducts(orderId) {
  const { data: order, error } = await supabase.from('orders').select('*').eq('id', orderId).single();
  if (error || !order) return { error: 'Order not found' };

  let items = [];
  try { items = typeof order.products === 'string' ? JSON.parse(order.products) : (order.products || []); } catch (e) { items = []; }

  const productIds = items.map(i => i.product_id).filter(Boolean);
  let productsById = {};
  if (productIds.length) {
    const { data: products } = await supabase.from('products').select('*').in('id', productIds);
    (products || []).forEach(p => { productsById[p.id] = p; });
  }

  const orderLines = items.map(i => ({ product: productsById[i.product_id] || { name: i.name }, quantity: i.quantity || 1 }));
  return { order, orderLines };
}

// Check pincode serviceability (used by admin, and safe enough to also call from checkout later)
app.get('/api/admin/delhivery/serviceability', authenticateUser, requireAdmin, async (req, res) => {
  const result = await delhiveryService.checkServiceability(supabase, { pincode: req.query.pincode });
  res.status(result.success ? 200 : 400).json(result);
});

// Create a Delhivery shipment for an order — the "one click" from the requirements.
app.post('/api/admin/orders/:id/create-shipment', authenticateUser, requireAdmin, async (req, res) => {
  const { order, orderLines, error } = await loadOrderWithProducts(req.params.id);
  if (error) return res.status(404).json({ error });

  // Prevent duplicate shipment creation (idempotency guard).
  if (order.delhivery_shipment_id) {
    return res.status(409).json({ error: 'A shipment already exists for this order.', awbNumber: order.awb_number });
  }

  const problems = validateShippingData(orderLines);
  if (!order.pin_code) problems.push('Order is missing a pincode.');
  if (!order.state) problems.push('Order is missing a state.');
  if (!order.address) problems.push('Order is missing a shipping address.');
  if (problems.length) return res.status(400).json({ error: 'Cannot create shipment — missing data.', problems });

  const pkg = calculatePackage(orderLines);
  const totalQuantity = orderLines.reduce((s, l) => s + (Number(l.quantity) || 1), 0);
  const productsDesc = orderLines.map(l => l.product?.name).filter(Boolean).join(', ').slice(0, 200);

  const result = await delhiveryService.createShipment(supabase, {
    order: { ...order, total_quantity: totalQuantity, products_desc: productsDesc },
    pkg
  });

  if (!result.success) return res.status(400).json({ error: result.error, details: result.raw });

  const { error: updateError } = await supabase.from('orders').update({
    awb_number: result.data.awbNumber,
    delhivery_shipment_id: result.data.delhiveryShipmentId,
    shipment_status: result.data.shipmentStatus,
    tracking_url: result.data.trackingUrl,
    tracking_id: result.data.awbNumber,
    courier_name: 'Delhivery',
    pickup_location: result.data.pickupLocation,
    shipment_api_response: result.data.apiResponse,
    shipment_created_at: new Date().toISOString(),
    package_length_cm: pkg.lengthCm,
    package_width_cm: pkg.widthCm,
    package_height_cm: pkg.heightCm,
    weight_kg: pkg.totalWeightKg
  }).eq('id', order.id);

  if (updateError) return res.status(500).json({ error: 'Shipment created with Delhivery but saving it failed: ' + updateError.message });

  res.json({ success: true, data: result.data });
});

// Refresh / fetch the latest tracking status for an order's shipment.
app.get('/api/admin/orders/:id/track-shipment', authenticateUser, requireAdmin, async (req, res) => {
  const { data: order, error } = await supabase.from('orders').select('id, awb_number').eq('id', req.params.id).single();
  if (error || !order) return res.status(404).json({ error: 'Order not found' });

  const result = await delhiveryService.trackShipment(supabase, { orderId: order.id, awbNumber: order.awb_number });
  if (!result.success) return res.status(400).json({ error: result.error });

  await supabase.from('orders').update({
    shipment_status: result.data.status,
    shipment_last_tracked_at: new Date().toISOString(),
    shipment_latest_event: result.data.latestEvent
  }).eq('id', order.id);

  res.json({ success: true, data: result.data });
});

// Cancel a shipment.
app.post('/api/admin/orders/:id/cancel-shipment', authenticateUser, requireAdmin, async (req, res) => {
  const { data: order, error } = await supabase.from('orders').select('id, awb_number').eq('id', req.params.id).single();
  if (error || !order) return res.status(404).json({ error: 'Order not found' });

  const result = await delhiveryService.cancelShipment(supabase, { orderId: order.id, awbNumber: order.awb_number });
  if (!result.success) return res.status(400).json({ error: result.error });

  await supabase.from('orders').update({ shipment_status: 'cancelled' }).eq('id', order.id);
  res.json({ success: true });
});

// Get a printable shipping label URL for an order.
app.get('/api/admin/orders/:id/shipping-label', authenticateUser, requireAdmin, async (req, res) => {
  const { data: order, error } = await supabase.from('orders').select('id, awb_number').eq('id', req.params.id).single();
  if (error || !order) return res.status(404).json({ error: 'Order not found' });

  const result = await delhiveryService.downloadShippingLabel(supabase, { orderId: order.id, awbNumber: order.awb_number });
  if (!result.success) return res.status(400).json({ error: result.error });

  await supabase.from('orders').update({ shipping_label_url: result.data.labelUrl }).eq('id', order.id);
  res.json({ success: true, data: result.data });
});

// Request a courier pickup for shipments ready to go.
app.post('/api/admin/delhivery/request-pickup', authenticateUser, requireAdmin, async (req, res) => {
  const { pickupDate, pickupTime, packageCount } = req.body;
  const result = await delhiveryService.requestPickup(supabase, { pickupDate, pickupTime, packageCount });
  res.status(result.success ? 200 : 400).json(result);
});

app.get('/api/admin/orders/export-csv', authenticateUser, requireAdmin, async (req, res) => {
  try {
    const { all, date } = req.query;
    let query = supabase.from('orders').select('*');
    
    if (all === 'true') {
      // Export all orders
      query = query.order('created_at', { ascending: false });
    } else if (date) {
      // Export for a specific date (local IST boundaries)
      const targetDate = new Date(date);
      const utcOffset = 5.5 * 60 * 60 * 1000;
      
      const year = targetDate.getUTCFullYear();
      const month = targetDate.getUTCMonth();
      const day = targetDate.getUTCDate();
      
      // Construct local IST boundaries in absolute UTC time
      const startOfDayUTC = new Date(Date.UTC(year, month, day, 0, 0, 0) - utcOffset);
      const endOfDayUTC = new Date(startOfDayUTC.getTime() + 24 * 60 * 60 * 1000);
      
      query = query
        .gte('created_at', startOfDayUTC.toISOString())
        .lt('created_at', endOfDayUTC.toISOString())
        .order('created_at', { ascending: false });
    } else {
      // Default to export all orders if no specific filter is requested
      query = query.order('created_at', { ascending: false });
    }

    const { data: orders, error } = await query;
    if (error) throw error;
    
    const headers = [
      'Order ID',
      'Customer Name',
      'Mobile Number',
      'Full Address',
      'PIN Code',
      'State',
      'Shipping Zone',
      'Shipping Charge',
      'Order Weight (kg)',
      'Products',
      'Courier Name',
      'Tracking ID',
      'Tracking URL',
      'Order Status',
      'Order Date'
    ];
    
    const rows = [headers.join(',')];
    
    for (const o of (orders || [])) {
      const escape = (val) => {
        if (val === null || val === undefined) return '""';
        const str = String(val).replace(/"/g, '""');
        return `"${str}"`;
      };
      
      let state = o.state;
      let pinCode = o.pin_code;
      let weight = o.weight_kg;
      
      if (!state || !pinCode) {
        const parsed = parseAddressString(o.address);
        state = state || parsed.state;
        pinCode = pinCode || parsed.pincode;
      }
      
      if (!weight) {
        let items = [];
        try { items = typeof o.products === 'string' ? JSON.parse(o.products) : o.products; } catch(e){}
        if (Array.isArray(items)) {
          let calculatedW = 0;
          items.forEach(i => {
            calculatedW += getWeightFromProductName(i.name || '', Number(i.quantity) || 1);
          });
          weight = calculatedW;
        }
      }
      
      let prodList = [];
      try {
        const items = typeof o.products === 'string' ? JSON.parse(o.products) : o.products;
        if (Array.isArray(items)) {
          prodList = items.map(item => `${item.name} (x${item.quantity})`);
        }
      } catch (e) {}
      const productsStr = prodList.join('; ');
      
      const row = [
        escape(o.id),
        escape(o.full_name),
        escape(o.phone),
        escape(o.address),
        escape(pinCode),
        escape(state),
        escape(o.shipping_zone),
        escape(o.shipping_charge),
        escape(weight),
        escape(productsStr),
        escape(o.courier_name),
        escape(o.tracking_id),
        escape(o.tracking_url),
        escape(o.order_status),
        escape(o.created_at)
      ];
      rows.push(row.join(','));
    }
    
    const csvContent = rows.join('\r\n');
    
    res.setHeader('Content-Type', 'text/csv');
    const dateStr = date || 'all';
    res.setHeader('Content-Disposition', `attachment; filename=earthnsol-orders-${dateStr}.csv`);
    res.status(200).send(csvContent);
    
  } catch (err) {
    console.error("Export CSV Error:", err);
    res.status(500).json({ error: 'Failed to export CSV: ' + err.message });
  }
});


// Run Server
const PORT = process.env.PORT || 3000;
app.listen(PORT, '0.0.0.0', () => {
  console.log(`Server running on ${PORT}`);
});
