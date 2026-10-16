const { createClient } = require('@supabase/supabase-js');
require('dotenv').config({ path: './.env' });

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_KEY);

async function search() {
  const tables = ['deals', 'products', 'coupons', 'shipping_rules', 'orders'];
  
  for (const table of tables) {
    try {
      const { data, error } = await supabase.from(table).select('*');
      if (error) {
        console.error(`Error fetching ${table}:`, error.message);
        continue;
      }
      
      data.forEach(row => {
        const rowStr = JSON.stringify(row);
        if (rowStr.includes('1599')) {
          console.log(`FOUND in table "${table}":`);
          console.log(row);
          console.log('---');
        }
      });
    } catch (e) {
      console.error(`Exception for ${table}:`, e.message);
    }
  }
  console.log('Search complete.');
}

search();
