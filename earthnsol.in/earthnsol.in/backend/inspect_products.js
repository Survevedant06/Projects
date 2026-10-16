const { createClient } = require('@supabase/supabase-js');
require('dotenv').config({ path: './.env' });

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_KEY);

async function inspect() {
  const { data, error } = await supabase.from('products').select('id, name, description');
  if (error) {
    console.error(error);
    return;
  }
  console.log('=== PRODUCTS ===');
  data.forEach(p => {
    if (p.description && (p.description.includes('1599') || p.description.toLowerCase().includes('delivery') || p.description.toLowerCase().includes('shipping') || p.description.toLowerCase().includes('free'))) {
      console.log(`Product ID: ${p.id}, Name: ${p.name}`);
      console.log(`Description: ${p.description}`);
      console.log('---');
    }
  });
}

inspect();
