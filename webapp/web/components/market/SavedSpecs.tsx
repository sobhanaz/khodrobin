'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { faNum, toman } from '@/lib/format';
import { market, MarketError, type Spec, specPath } from '@/lib/market';
import { onSpecsChange, type SavedSpec, savedSpecs, toggleSpec } from '@/lib/savedSpecs';

const DAY = new Intl.DateTimeFormat('fa-IR', { day: 'numeric', month: 'long' });

/** What moved since the car was saved, or why that cannot be said. */
export function moved(s: SavedSpec, now: Spec | 'gone' | 'unread' | undefined): string {
  if (now === undefined) return 'در حال خواندن…';
  if (now === 'unread') return 'قیمت امروزش خوانده نشد.';
  if (now === 'gone') return 'دیگر آگهی‌ای از این خودرو در نمایه نیست.';
  if (!now.median_reliable) return 'امروز کمتر از سه آگهی دارد، پس میانه‌ای نیست.';
  if (s.median === null) return `میانه‌ی امروز ${toman(now.median_price)}؛ روزی که نگه داشتی میانه نداشت.`;
  const d = now.median_price - s.median;
  if (d === 0) return `میانه‌ی امروز ${toman(now.median_price)}؛ از آن روز تکان نخورده.`;
  return `میانه‌ی امروز ${toman(now.median_price)}؛ ${toman(Math.abs(d))} ${d < 0 ? 'پایین‌تر' : 'بالاتر'} (${faNum((Math.abs(d) / s.median) * 100)}٪).`;
}

export default function SavedSpecs() {
  const [list, setList] = useState<SavedSpec[]>([]);
  const [now, setNow] = useState<Record<string, Spec | 'gone' | 'unread'>>({});
  useEffect(() => {
    const sync = () => setList(savedSpecs());
    sync();
    return onSpecsChange(sync);
  }, []);
  useEffect(() => {
    for (const s of list) {
      market<Spec>(`/specs/${s.key}`)
        .catch((e) => (e instanceof MarketError && e.status === 404 ? 'gone' as const : 'unread' as const))
        .then((r) => setNow((had) => ({ ...had, [s.key]: r })));
    }
  }, [list]);
  if (!list.length) return null;
  return (
    <section>
      <h2 className="m-0 mb-3 text-[20px] font-bold">خودروهایی که دنبال می‌کنی</h2>
      <ul className="m-0 p-0 list-none flex flex-col tiles">
        {list.map((s) => (
          <li key={s.key} className="p-4 flex flex-wrap items-center gap-x-6 gap-y-2">
            <div className="grow">
              <Link href={specPath(s.key)} className="text-[16px] font-bold text-ink">{s.name}</Link>
              <p className="m-0 mt-1 text-[13.5px] leading-7 text-ink-2 fig">{moved(s, now[s.key])}</p>
              {s.at && <p className="m-0 text-[12.5px] text-ink-3">از {DAY.format(new Date(s.at))}</p>}
            </div>
            <button type="button" className="btn" onClick={() => toggleSpec(s)}>برداشتن</button>
          </li>
        ))}
      </ul>
    </section>
  );
}
