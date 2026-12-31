'use client';

import Link from 'next/link';
import type { ReactNode } from 'react';
import { passwordRules } from '@/lib/account';

/* The pieces every account screen is made of. */
export function AccountShell({ title, sub, children }: { title: string; sub?: string; children: ReactNode }) {
  return (
    <div className="mx-auto w-full max-w-[440px] flex flex-col gap-5">
      <div>
        <p className="eyebrow">حساب نوربالا</p>
        <h1 className="m-0 text-[26px] font-bold">{title}</h1>
        {sub && <p className="mt-2 mb-0 text-[14px] leading-8 text-ink-2">{sub}</p>}
      </div>
      {children}
      <p className="m-0 text-[12.5px] leading-7 text-ink-3">
        جست‌وجو حساب نمی‌خواهد. حساب برای نگه‌داشتن جست‌وجو و هشدار جابه‌جایی قیمت است.
      </p>
    </div>
  );
}

export function Field({ id, label, value, onChange, type = 'text', autoComplete, err, hint, ltr }: {
  id: string; label: string; value: string; onChange: (v: string) => void; type?: string;
  autoComplete?: string; err?: string | null; hint?: string; ltr?: boolean;
}) {
  const note = err || hint;
  return (
    <div>
      <label htmlFor={id} className="block mb-1.5 text-[13px] text-ink-2">{label}</label>
      <input id={id} type={type} value={value} autoComplete={autoComplete} dir={ltr ? 'ltr' : undefined}
             aria-invalid={err ? true : undefined} aria-describedby={note ? `${id}-n` : undefined}
             onChange={(e) => onChange(e.target.value)}
             className="w-full min-h-[48px] bg-ground border border-line rounded-2xl px-4 text-[15px] text-ink focus:border-accent" />
      {note && <p id={`${id}-n`} className={`m-0 mt-1.5 text-[12.5px] leading-6 ${err ? 'text-bad' : 'text-ink-3'}`}>{note}</p>}
    </div>
  );
}

export function PasswordRules({ value }: { value: string }) {
  return (
    <ul className="m-0 p-0 list-none flex flex-col gap-1 text-[12.5px]" aria-live="polite">
      {passwordRules(value).map((r) => (
        <li key={r.fa} className={r.ok ? 'text-ink' : 'text-ink-3'}>{r.ok ? '✓' : '○'} {r.fa}</li>
      ))}
    </ul>
  );
}

export function Note({ tone, children }: { tone: 'good' | 'bad' | 'warn'; children: ReactNode }) {
  const c = { good: 'bg-good-soft text-ink', bad: 'bg-bad-soft text-bad', warn: 'bg-warn-soft text-warn' }[tone];
  return <div role={tone === 'bad' ? 'alert' : 'status'} className={`rounded-xl px-4 py-3 text-[14px] leading-7 ${c}`}>{children}</div>;
}

export function More({ children, href }: { children: ReactNode; href: string }) {
  return <Link href={href} className="text-[14px]">{children}</Link>;
}
