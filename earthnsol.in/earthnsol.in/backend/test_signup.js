require('dotenv').config();
const { createClient } = require('@supabase/supabase-js');

const supabaseUrl = process.env.SUPABASE_URL;
const supabaseKey = process.env.SUPABASE_KEY;

if (!supabaseUrl || !supabaseKey) {
  console.error('❌ Error: SUPABASE_URL and SUPABASE_KEY must be set in backend/.env');
  process.exit(1);
}

const supabase = createClient(supabaseUrl, supabaseKey, {
  auth: { persistSession: false }
});

async function runTest() {
  const testEmail = `test_${Date.now()}@earthnsol.in`;
  const testPassword = 'TestPassword123!';
  
  console.log(`\n🚀 Sending signup request to Supabase Auth...`);
  console.log(`📧 Email: ${testEmail}`);
  console.log(`🔑 Password: ${testPassword}`);

  try {
    const { data, error } = await supabase.auth.signUp({
      email: testEmail,
      password: testPassword,
      options: {
        data: {
          full_name: 'Test SMTP User',
          role: 'user'
        }
      }
    });

    if (error) {
      console.error('\n❌ Supabase Auth returned an error:');
      console.error(JSON.stringify(error, null, 2));
      return;
    }

    console.log('\n✅ Signup call succeeded!');
    console.log('--------------------------------------------------');
    console.log('User ID:', data.user?.id);
    console.log('User Email:', data.user?.email);
    console.log('Confirmation Sent At:', data.user?.confirmation_sent_at);
    console.log('Identities count:', data.user?.identities?.length);
    console.log('Session present:', !!data.session);
    console.log('--------------------------------------------------');
    console.log('\nFull Response Data:');
    console.log(JSON.stringify(data, null, 2));
    console.log('\n👉 If "confirmation_sent_at" is populated above, Supabase triggered the email.');
    console.log('👉 If no email arrives, check the SMTP logs in your Resend Dashboard (Logs tab) or double check your custom SMTP settings in Supabase.');

  } catch (err) {
    console.error('\n❌ Unhandled exception during signup:');
    console.error(err);
  }
}

runTest();
