/**
 * EarthNsol — Shipping Calculation Service
 */

/**
 * Determines the shipping zone based on state, city, and pincode.
 * 
 * Hierarchy:
 * 1. Special/Remote locations (₹149)
 * 2. Ratnagiri District (₹49)
 * 3. Metro cities (₹79)
 * 4. Maharashtra (excluding Ratnagiri/Metro) (₹69)
 * 5. Rest of India (₹99)
 */
function determineZone(state = '', city = '', pinCode = '') {
  const s = String(state || '').toLowerCase().trim();
  const c = String(city || '').toLowerCase().trim();
  const p = String(pinCode || '').toLowerCase().trim();

  // 1. Special / Remote Locations
  const specialStates = [
    'kerala', 'jammu', 'kashmir', 'ladakh', 
    'assam', 'meghalaya', 'mizoram', 'tripura', 'manipur', 'nagaland', 'arunachal', 'sikkim',
    'andaman', 'nicobar', 'lakshadweep'
  ];
  if (specialStates.some(x => s.includes(x)) || s.includes('north east') || s.includes('northeast')) {
    return 'special';
  }

  // 2. Ratnagiri District
  if (c.includes('ratnagiri') || p.startsWith('4156') || p.startsWith('4157') || p.startsWith('4158') || p.startsWith('4167')) {
    return 'ratnagiri';
  }

  // 3. Metro Cities (Metro pricing takes precedence over standard state pricing)
  const metros = ['mumbai', 'pune', 'delhi', 'bengaluru', 'bangalore', 'chennai', 'hyderabad', 'kolkata', 'calcutta', 'ahmedabad'];
  if (metros.some(m => c.includes(m) || s.includes(m))) {
    return 'metro';
  }

  // 4. Maharashtra (excluding Ratnagiri/Metros)
  if (s.includes('maharashtra') || s === 'mh') {
    return 'maharashtra';
  }

  // 5. Rest of India
  return 'rest_of_india';
}

/**
 * Extracts weight in kg from product name or variant string
 */
function getWeightFromProductName(name = '', quantity = 1) {
  const n = String(name || '').toLowerCase();
  let weight = 0;

  // Match "X kg" or "X litre" or "X l"
  const kgMatch = n.match(/(\d+(?:\.\d+)?)\s*(?:kg|kg\.|litre|liter|l\b)/);
  if (kgMatch) {
    weight = parseFloat(kgMatch[1]);
  } else {
    // Match "X g", "X gm", "X ml", "X gram"
    const gMatch = n.match(/(\d+(?:\.\d+)?)\s*(?:g|gm|ml|gram)/);
    if (gMatch) {
      weight = parseFloat(gMatch[1]) / 1000;
    } else {
      weight = 1.0; // Fallback default weight of 1kg per item
    }
  }

  return weight * Number(quantity || 1);
}

module.exports = {
  determineZone,
  getWeightFromProductName
};
