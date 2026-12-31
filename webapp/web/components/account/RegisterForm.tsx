'use client';

import { useState } from 'react';
import { AccountShell, Field, More, Note, PasswordRules } from '@/components/account/Form';
import { accountJson, emailOk, passwordRules } from '@/lib/account';

export default function RegisterForm() {
  const [email, setEmail] = useState('');
  const [pw, setPw] = useState('');
  const [news, setNews] = useState(false);
  const [busy, setBusy] = useState(false);
  const [said, setSaid] = useState('');
  const [sent, setSent] = useState('');
  const [again, setAgain] = useState(false);
  if (sent) {
    return (
      <AccountShell title="ایمیلت را ببین">
        <Note tone="good">{sent} <bdi className="num">{email}</bdi></Note>
        <p className="m-0 text-[14px] leading-8 text-ink-2">نرسید؟ پوشه‌ی اسپم را نگاه کن. کد شش‌رقمی ایمیل را هم می‌شود در <More href="/verify">همین‌جا</More> نوشت.</p>
        <button type="button" className="btn" disabled={again}
                onClick={() => { setAgain(true); void accountJson('/resend', 'POST', { email: email.trim() }).catch(() => {}); }}>
          {again ? 'دوباره فرستاده شد' : 'دوباره بفرست'}
        </button>
      </AccountShell>
    );
  }
  return (
    <AccountShell title="ساخت حساب">
      <form className="panel flex flex-col gap-4" onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true); setSaid('');
        try {
          setSent((await accountJson<{ message: string }>('/register', 'POST',
            { email: email.trim(), password: pw, marketing_consent: news })).message);
        } catch (x) {
          setSaid((x as Error).message);
        }
        setBusy(false);
      }}>
        <Field id="r-email" label="ایمیل" type="email" ltr autoComplete="username" value={email} onChange={setEmail} />
        <Field id="r-pass" label="رمز عبور" type="password" ltr autoComplete="new-password" value={pw} onChange={setPw} />
        <PasswordRules value={pw} />
        <label className="flex min-h-[44px] items-center gap-3 text-[14px] text-ink-2">
          <input type="checkbox" checked={news} onChange={(e) => setNews(e.target.checked)} className="size-5 accent-[var(--accent)]" />
          خبر قابلیت‌های تازه را هم ایمیل کنید
        </label>
        {said && <Note tone="bad">{said}</Note>}
        <button type="submit" className="btn-solid min-h-[48px]" disabled={busy || !emailOk(email) || !passwordRules(pw).every((r) => r.ok)}>
          {busy ? 'در حال ساخت…' : 'ساخت حساب'}
        </button>
        <More href="/login">حساب داری؟ وارد شو</More>
      </form>
    </AccountShell>
  );
}
