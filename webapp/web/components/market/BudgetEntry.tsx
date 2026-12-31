'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useId, useState } from 'react';
import { MAX_MILLIONS, sayMillions } from '@/lib/budget';
import { asciiDigits, faNum } from '@/lib/format';

const SAID = [300, 500, 800, 1200, 2000, 3000];

/** For the reader who cannot name a car but knows what they can spend. */
export default function BudgetEntry() {
  const id = useId();
  const router = useRouter();
  const [v, setV] = useState('');
  const n = Number(v || '0');
  const ok = n >= 1 && n <= MAX_MILLIONS;
  return (
    <section className="panel" aria-labelledby={`${id}-h`}>
      <h2 id={`${id}-h`} className="m-0 text-[20px] font-bold">با چه بودجه‌ای دنبال خودرویی؟</h2>
      <form className="mt-4 flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); if (ok) router.push(`/budget/${n}`); }}>
        <div className="flex-1 min-w-[180px]">
          <label htmlFor={id} className="block mb-1.5 text-[13px] text-ink-2">بودجه، به میلیون تومان</label>
          <input id={id} inputMode="numeric" autoComplete="off" value={v ? faNum(n) : ''} placeholder="۸۵۰"
                 onChange={(e) => setV(asciiDigits(e.target.value).replace(/\D/g, '').slice(0, 6))}
                 className="w-full bg-ground border border-line rounded-2xl px-4 py-3 text-[15px] text-ink placeholder:text-ink-3 focus:border-accent" />
        </div>
        <button type="submit" className="btn-solid px-7 min-h-[48px]" disabled={!ok}>ببین چه هست</button>
      </form>
      <ul className="m-0 mt-3 p-0 list-none flex flex-wrap gap-2">
        {SAID.map((m) => (
          <li key={m}>
            <Link href={`/budget/${m}`} className="inline-flex min-h-[36px] items-center rounded-full border border-line px-3 text-[13px] text-ink-2 no-underline hover:border-accent">
              تا {sayMillions(m)}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
