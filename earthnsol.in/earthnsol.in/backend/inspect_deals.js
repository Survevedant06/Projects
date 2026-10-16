const { createClient } = require('@supabase/supabase-js');
require('dotenv').config({ path: './.env' });

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_KEY);

async function inspect() {
  const { data: deals, error: dErr } = await supabase.from('deals').select('*');
  console.log('=== DEALS ===');
  console.log(deals);
  if (dErr) console.error(dErr);

  try {
    const { data: marquee, error: mErr } = await supabase.from('marquee').select('*');
    console.log('=== MARQUEE ===');
    console.log(marquee);
    if (mErr) console.error(mErr);
  } catch(e) {
    console.log('No marquee table or error:', e.message);
  }
}

inspect();
