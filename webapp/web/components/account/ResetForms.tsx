'use client';

import { useSearchParams } from 'next/navigation';
import { useState } from 'react';
import { AccountShell, Field, More, Note, PasswordRules } from '@/components/account/Form';
import { accountJson, emailOk, passwordRules } from '@/lib/account';
import { asciiDigits } from '@/lib/format';

export function ForgotForm() {
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  return (
    <AccountShell title="بازیابی رمز" sub="ایمیلت را بنویس تا لینک انتخاب رمز تازه بیاید.">
      {sent ? <Note tone="good">اگر حسابی با این ایمیل باشد، لینک فرستاده شد. یک ساعت اعتبار دارد و یک بار کار می‌کند.</Note> : (
        <form className="panel flex flex-col gap-4" onSubmit={(e) => {
          e.preventDefault();
          // The same words for an address that has an account and one that has none.
          void accountJson('/forgot', 'POST', { email: email.trim() }).catch(() => {}).then(() => setSent(true));
        }}>
          <Field id="f-email" label="ایمیل" type="email" ltr autoComplete="username" value={email} onChange={setEmail} />
          <button type="submit" className="btn-solid min-h-[48px]" disabled={!emailOk(email)}>فرستادن لینک</button>
        </form>
      )}
      <More href="/login">برگشت به ورود</More>
    </AccountShell>
  );
}

export function ResetForm() {
  const token = useSearchParams().get('token') ?? '';
  const [pw, setPw] = useState('');
  const [said, setSaid] = useState('');
  const [done, setDone] = useState(false);
  return (
    <AccountShell title="رمز تازه">
      {!token ? <Note tone="warn">لینک کامل نیست. آن را کامل از ایمیل باز کن، یا <More href="/forgot">لینک تازه بگیر</More>.</Note>
        : done ? <Note tone="good">رمز عوض شد و همه‌ی نشست‌های قبلی بسته شدند. <More href="/login">با رمز تازه وارد شو</More>.</Note> : (
          <form className="panel flex flex-col gap-4" onSubmit={async (e) => {
            e.preventDefault();
            setSaid('');
            await accountJson('/reset', 'POST', { token, password: pw }).then(() => setDone(true), (x: Error) => setSaid(x.message));
          }}>
            <Field id="n-pass" label="رمز تازه" type="password" ltr autoComplete="new-password" value={pw} onChange={setPw} />
            <PasswordRules value={pw} />
            {said && <Note tone="bad">{said}</Note>}
            <button type="submit" className="btn-solid min-h-[48px]" disabled={!passwordRules(pw).every((r) => r.ok)}>تغییر رمز</button>
          </form>
        )}
    </AccountShell>
  );
}

/** The six digits a verification mail carries beside its link, for a mail program
 *  that breaks the link. */
export function CodeForm() {
  const [code, setCode] = useState('');
  const [said, setSaid] = useState<{ tone: 'good' | 'bad'; fa: string } | null>(null);
  if (said?.tone === 'good') return <Note tone="good">{said.fa} <More href="/login">ورود</More></Note>;
  return (
    <form className="panel flex flex-col gap-4" onSubmit={async (e) => {
      e.preventDefault();
      await accountJson<{ message: string }>('/verify/code', 'POST', { code })
        .then((r) => setSaid({ tone: 'good', fa: r.message }), (x: Error) => setSaid({ tone: 'bad', fa: x.message }));
    }}>
      <Field id="v-code" label="کد شش‌رقمی ایمیل" ltr autoComplete="one-time-code" value={code}
             onChange={(v) => setCode(asciiDigits(v).replace(/\D/g, '').slice(0, 6))} />
      {said && <Note tone="bad">{said.fa}</Note>}
      <button type="submit" className="btn-solid min-h-[48px]" disabled={code.length !== 6}>تأیید</button>
    </form>
  );
}
