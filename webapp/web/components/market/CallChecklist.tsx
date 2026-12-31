import { faNum } from '@/lib/format';
import type { Offer } from '@/lib/market';

/* A warning that stays a warning dies on the page. Turned into a question, the
   seller answers it. The codes are the crawler's (plausibility.py, build_index.py);
   one this list does not know keeps the crawler's own sentence. */
const ASK: Record<string, string> = {
  zero_km_with_bodywork: 'آگهی می‌گوید صفر کیلومتر ولی بدنه رنگ یا تعویض دارد؛ دلیلش را بپرس.',
  not_a_car_yet: 'این حواله یا پیش‌فروش است، نه خودروی آماده؛ زمان تحویل و سند را بپرس.',
  instalment_price: 'قیمت اقساطی است؛ قیمت نقدی نهایی را بپرس.',
  zero_km_old_car: 'کارکرد صفر برای این سن باورکردنی نیست؛ عدد کیلومترشمار را بپرس.',
  mileage_vs_age: 'کارکرد نسبت به سن خودرو غیرعادی زیاد است؛ سابقه‌ی کار را بپرس.',
  mileage_sentinel: 'عدد کارکرد باورکردنی نیست؛ کیلومتر دقیق را بپرس.',
  price_outlier: 'قیمت با بقیه‌ی آگهی‌های همین خودرو فاصله‌ی زیادی دارد؛ دلیلش را بپرس.',
  off_market_sale: 'آگهی فروش دولتی یا سازمانی است؛ مبلغ نهایی و شرایط تحویل را بپرس.',
};

export default function CallChecklist({ offers }: { offers: Offer[] }) {
  const by = new Map<string, { fa: string; n: number }>();
  for (const f of offers.flatMap((o) => o.flags ?? [])) {
    by.set(f.code, { fa: ASK[f.code] ?? f.message, n: (by.get(f.code)?.n ?? 0) + 1 });
  }
  if (by.size === 0) {
    return <p className="m-0 text-[14px] leading-8 text-ink-2">در آگهی‌های این خودرو تناقضی پیدا نکردیم؛ سند، رنگ بدنه و کارکرد را باز هم حضوری ببین.</p>;
  }
  return (
    <ul className="m-0 ps-5 list-disc marker:text-accent flex flex-col gap-2 text-[14px] leading-8 text-ink-2">
      {[...by].map(([code, x]) => (
        <li key={code}>{x.fa}{x.n > 1 && <span className="text-ink-3"> (در {faNum(x.n)} آگهی)</span>}</li>
      ))}
    </ul>
  );
}
