'use client';

import { useRouter, useSearchParams } from 'next/navigation';
import { useState } from 'react';
import { AccountShell, Field, More, Note } from '@/components/account/Form';
import { emailOk, login } from '@/lib/account';

export default function LoginForm() {
  const next = useSearchParams().get('next') ?? '';
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [pw, setPw] = useState('');
  const [busy, setBusy] = useState(false);
  const [said, setSaid] = useState('');
  return (
    <AccountShell title="ورود">
      <form className="panel flex flex-col gap-4" onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true); setSaid('');
        try {
          await login(email.trim(), pw);
          // This origin's own paths only: an open redirect lends a phishing page this address.
          router.replace(/^\/(?![/\\])/.test(next) ? next : '/account');
        } catch (x) {
          setSaid((x as Error).message);
          setBusy(false);
        }
      }}>
        <Field id="l-email" label="ایمیل" type="email" ltr autoComplete="username" value={email} onChange={setEmail} />
        <Field id="l-pass" label="رمز عبور" type="password" ltr autoComplete="current-password" value={pw} onChange={setPw} />
        {said && <Note tone="bad">{said}</Note>}
        <button type="submit" className="btn-solid min-h-[48px]" disabled={busy || !emailOk(email) || !pw}>{busy ? 'در حال ورود…' : 'ورود'}</button>
        <div className="flex justify-between"><More href="/forgot">رمزت را فراموش کرده‌ای؟</More><More href="/register">ساخت حساب</More></div>
      </form>
    </AccountShell>
  );
}
