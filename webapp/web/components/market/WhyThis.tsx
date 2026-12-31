'use client';

import { useEffect, useState } from 'react';
import { faNum } from '@/lib/format';
import { market } from '@/lib/market';

export interface Explained {
  text: string; source: string; rejected_numbers?: number[]; rejected_topics?: string[];
}

const REASONS: Record<string, string> = {
  loss_framing_on_price: 'مدل ارزان‌ترین قیمت را چیزی جا زد که از دست می‌دهی.',
  loss_framing_on_mileage: 'مدل کمترین کارکرد را چیزی جا زد که از دست می‌دهی.',
};

function rejected(d: Explained): string {
  return [
    d.rejected_numbers?.length ? `مدل عددی گفت که در داده نبود (${d.rejected_numbers.map(faNum).join('، ')}).` : '',
    // A reason added later still shows, by its own name, until it has a sentence here.
    ...(d.rejected_topics ?? []).map((t) => REASONS[t] ?? (t.startsWith('source:')
      ? `مدل به «${t.slice(7)}» ارجاع داد که آگهی‌ای از آن اینجا نیست.` : `ادعای بررسی‌نشده: ${t}.`)),
  ].filter(Boolean).join(' ');
}

/** The one place a language model speaks. It is handed the card's own figures, and
 *  what it writes is checked against them before it is shown (services/ai); what
 *  failed the check is said, with the sentence that took its place. */
export function Explanation({ d }: { d: Explained }) {
  if (!d.text) return <p className="m-0 text-[14px] text-ink-3">توضیحی در دسترس نیست.</p>;
  const why = rejected(d);
  return (
    <>
      <p className="m-0 text-[15px] leading-[2] max-w-[68ch]">{d.text}</p>
      <p className="m-0 mt-3 text-[12.5px] text-ink-3">
        {d.source === 'llm' ? 'نوشته‌ی یک مدل زبانی، سنجیده با عددهای همین صفحه.' : 'جمله‌ای که مستقیم از عددهای همین صفحه ساخته شده.'}
      </p>
      {why && <p className="m-0 mt-2 rounded-xl bg-warn-soft px-3 py-2 text-[12.5px] leading-6 text-warn">⚑ {why} پس نوشته‌ی مدل رد شد.</p>}
    </>
  );
}

export default function WhyThis({ specKey }: { specKey: string }) {
  const [d, setD] = useState<Explained | null>(null);
  useEffect(() => {
    market<Explained>(`/explain/${specKey}`).then(setD).catch(() => setD({ text: '', source: 'unavailable' }));
  }, [specKey]);
  return d ? <Explanation d={d} />
    : <p className="m-0 text-[14px] text-ink-3">در حال نوشتن… برای خودروهای کم‌بازدید چند ثانیه طول می‌کشد.</p>;
}
