// The reader's account in a browser: made, confirmed, signed in to after a reload,
// a search kept with an alert, a car followed, and signed out of. The mail's link is
// read from the database a mail would have been written from, by the caller:
//
//   NURBALA_SITE=http://localhost:8088 NURBALA_VERIFY="<command that confirms the address $1>" node e2e/accounts.mjs
import { execFileSync } from 'node:child_process';
import { chromium } from 'playwright';

const SITE = (process.env.NURBALA_SITE || 'http://localhost:3000').replace(/\/$/, '');
const email = `walk-${Date.now()}@example.com`;
const password = `Walk-${crypto.randomUUID()}`;
const browser = await chromium.launch();
const ctx = await browser.newContext({ locale: 'fa-IR' });
const page = await ctx.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
let step = '';
try {
  step = 'sign up';
  await page.goto(`${SITE}/register`, { waitUntil: 'networkidle' });
  await page.getByLabel('ایمیل', { exact: true }).fill(email);
  await page.getByLabel('رمز عبور').fill(password);
  await page.getByRole('button', { name: 'ساخت حساب' }).click();
  await page.getByRole('heading', { name: 'ایمیلت را ببین' }).waitFor();
  step = 'confirm the address';
  execFileSync('/bin/sh', ['-c', process.env.NURBALA_VERIFY, 'sh', email]);
  step = 'sign in, and be sent where the page was going';
  await page.goto(`${SITE}/account`, { waitUntil: 'networkidle' });
  await page.waitForURL('**/login?next=/account');
  await page.getByLabel('ایمیل').fill(email);
  await page.getByLabel('رمز عبور').fill(password);
  await page.getByRole('button', { name: 'ورود', exact: true }).click();
  await page.getByRole('heading', { name: 'حساب من' }).waitFor();
  step = 'still signed in after a reload';
  await page.reload({ waitUntil: 'networkidle' });
  await page.getByRole('heading', { name: 'حساب من' }).waitFor();
  step = 'keep a search with an alert';
  await page.getByLabel('جمله‌ی جست‌وجو').fill('پژو ۲۰۶ زیر ۱.۵ میلیارد');
  await page.getByLabel('وقتی میانه‌ی قیمت جابه‌جا شد ایمیل بزن').check();
  await page.getByRole('button', { name: 'نگه دار' }).click();
  await page.getByText('هشدار از ۵٪ جابه‌جایی').waitFor();
  step = 'the kept search opens its results';
  await page.getByRole('link', { name: 'پژو ۲۰۶ زیر ۱.۵ میلیارد' }).click();
  await page.locator('[data-listing]').first().waitFor();
  step = 'follow a car and find it kept';
  await page.locator('[data-spec] h3 a').first().click();
  await page.getByRole('button', { name: 'قیمتش را دنبال کن' }).click();
  await page.goto(`${SITE}/saved`, { waitUntil: 'networkidle' });
  await page.getByText(/میانه‌ی امروز|کمتر از سه آگهی/).first().waitFor();
  step = 'the admin console is closed to a reader';
  await page.goto(`${SITE}/admin`, { waitUntil: 'networkidle' });
  await page.getByText('این صفحه فقط برای حساب مدیر است.').waitFor();
  step = 'a message is kept';
  await page.goto(`${SITE}/contact`, { waitUntil: 'networkidle' });
  await page.getByLabel('نام', { exact: true }).fill('آزمون');
  await page.getByLabel('ایمیل').fill(email);
  await page.getByLabel('پیام').fill('یک پیام برای آزمون فرم تماس.');
  await page.getByRole('button', { name: 'بفرست' }).click();
  await page.getByText('پیامت رسید').waitFor();
  step = 'sign out';
  await page.goto(`${SITE}/account`, { waitUntil: 'networkidle' });
  await page.getByRole('button', { name: 'خروج' }).click();
  await page.waitForURL('**/login**');
  step = 'no error on the way';
  if (errors.length) throw new Error(errors.join(' | '));
  console.log('an account made, confirmed, kept across a reload, a search and a car kept, a message sent, and signed out');
} catch (e) {
  console.log(`✗ ${step}: ${e.message.split('\n')[0]}`);
  process.exitCode = 1;
} finally {
  await browser.close();
}
