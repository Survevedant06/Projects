const { createClient } = require('@supabase/supabase-js');
require('dotenv').config();

const supabaseUrl = process.env.SUPABASE_URL;
const supabaseKey = process.env.SUPABASE_KEY;

if (!supabaseUrl || !supabaseKey) {
  console.error("Missing SUPABASE_URL or SUPABASE_KEY in env");
  process.exit(1);
}

const supabase = createClient(supabaseUrl, supabaseKey);

async function testSchema() {
  console.log("Checking products table...");
  const { data: prodData, error: prodError } = await supabase
    .from('products')
    .select('id, name, sku, weight_kg, length_cm, width_cm, height_cm')
    .limit(1);

  if (prodError) {
    console.error("Products query error:", prodError.message);
  } else {
    console.log("Products columns check passed! Row sample:", prodData);
  }

  console.log("Checking orders table...");
  const { data: orderData, error: orderError } = await supabase
    .from('orders')
    .select('id, city, country, package_length_cm, package_width_cm, package_height_cm, shipment_status, awb_number, delhivery_shipment_id, shipping_label_url, pickup_location, shipment_api_response, shipment_created_at, shipment_last_tracked_at, shipment_latest_event')
    .limit(1);

  if (orderError) {
    console.error("Orders query error:", orderError.message);
  } else {
    console.log("Orders columns check passed! Row sample:", orderData);
  }
}

testSchema();
