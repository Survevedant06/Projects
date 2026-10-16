const { createClient } = require('@supabase/supabase-js');
require('dotenv').config({ path: './.env' });

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_KEY);

async function inspect() {
  const { data, error } = await supabase.from('shipping_rules').select('*');
  console.log('=== SHIPPING RULES ===');
  console.log(data);
  if (error) console.error(error);
}

inspect();
