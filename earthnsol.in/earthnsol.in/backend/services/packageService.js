/**
 * EarthNsol — Package Calculation Service
 *
 * Turns an order's line items into a single shippable package (total weight +
 * outer dimensions) using each product's real weight_kg/length_cm/width_cm/
 * height_cm, and validates that nothing required is missing before a
 * shipment is created with Delhivery.
 */

const DEFAULT_PACKAGING_BUFFER_CM = 2; // padding/void-fill space added around the stacked contents
const MIN_DIMENSION_CM = 5;             // Delhivery rejects unrealistically tiny packages

/**
 * Checks every ordered product has the data needed to ship it, and returns a
 * list of human-readable problems (empty array = all good).
 *
 * @param {Array<{product: object, quantity: number}>} orderLines
 */
function validateShippingData(orderLines) {
  const problems = [];
  for (const line of orderLines) {
    const p = line.product || {};
    const label = p.name || p.id || 'Unknown product';
    if (!p.weight_kg || Number(p.weight_kg) <= 0) {
      problems.push(`"${label}" is missing a weight (weight_kg). Set it in the product's edit form.`);
    }
    if (!p.length_cm || !p.width_cm || !p.height_cm) {
      problems.push(`"${label}" is missing package dimensions (length/width/height in cm). Set them in the product's edit form.`);
    }
  }
  return problems;
}

/**
 * Calculates a single combined package for an order made up of one or more
 * products, each possibly with a different quantity.
 *
 * Packing algorithm (deliberately simple and conservative, not true 3D
 * bin-packing — good enough for a small/medium catalog and easy to reason
 * about; swap out later for a smarter packer if the catalog grows):
 *   - Weight: sum of (product weight * quantity) for every line, unrounded.
 *   - Footprint (length x width): the largest single-item footprint across
 *     all lines — assumes items are laid/stacked within that footprint
 *     rather than side-by-side, which is the safer (larger) assumption.
 *   - Height: items are assumed stacked, so height is the sum of
 *     (product height * quantity) across all lines.
 *   - A small buffer is added to each dimension for box walls/padding.
 *
 * @param {Array<{product: object, quantity: number}>} orderLines
 * @returns {{ totalWeightKg: number, lengthCm: number, widthCm: number, heightCm: number }}
 */
function calculatePackage(orderLines) {
  let totalWeightKg = 0;
  let maxLength = 0;
  let maxWidth = 0;
  let stackedHeight = 0;

  for (const line of orderLines) {
    const p = line.product || {};
    const qty = Number(line.quantity) || 1;

    totalWeightKg += (Number(p.weight_kg) || 0) * qty;
    maxLength = Math.max(maxLength, Number(p.length_cm) || 0);
    maxWidth = Math.max(maxWidth, Number(p.width_cm) || 0);
    stackedHeight += (Number(p.height_cm) || 0) * qty;
  }

  return {
    totalWeightKg: Number(totalWeightKg.toFixed(3)),
    lengthCm: Math.max(MIN_DIMENSION_CM, Math.round(maxLength + DEFAULT_PACKAGING_BUFFER_CM)),
    widthCm: Math.max(MIN_DIMENSION_CM, Math.round(maxWidth + DEFAULT_PACKAGING_BUFFER_CM)),
    heightCm: Math.max(MIN_DIMENSION_CM, Math.round(stackedHeight + DEFAULT_PACKAGING_BUFFER_CM))
  };
}

module.exports = { validateShippingData, calculatePackage };
