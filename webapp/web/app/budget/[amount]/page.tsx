import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import BudgetEntry from '@/components/market/BudgetEntry';
import { MAX_MILLIONS, sayMillions } from '@/lib/budget';
import SpecCard from '@/components/market/SpecCard';
import { asciiDigits, faNum } from '@/lib/format';
import { marketSearch, type Spec } from '@/lib/market';

/* «۸۵۰ میلیون دارم، چه می‌شود خرید؟» The amount in the address is whole millions
   of toman, as it is said aloud: /budget/850. */
type Params = Promise<{ amount: string }>;

async function amountOf(params: Params): Promise<number> {
  const raw = asciiDigits(decodeURIComponent((await params).amount)).trim();
  const n = /^\d{1,6}$/.test(raw) ? Number(raw) : 0;
  if (n < 1 || n > MAX_MILLIONS) notFound();
  return n;
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const n = await amountOf(params);
  return { title: `خودرو تا ${sayMillions(n)} تومان — نوربالا`, description: `خودروهای دست‌دومی که آگهی‌شان تا ${sayMillions(n)} تومان است، از پنج سایت.` };
}

export default async function BudgetPage({ params }: { params: Params }) {
  const n = await amountOf(params);
  const more = Math.round(n * 1.1);
  const [fits, wider] = await Promise.all([
    marketSearch({ q: '', mode: 'value', limit: 60, price_max: n * 1e6 }),
    marketSearch({ q: '', mode: 'value', limit: 1, price_max: more * 1e6 }).catch(() => null),
  ]);
  const { total } = fits.result;
  const extra = (wider?.result.total ?? total) - total;
  const groups = new Map<string, Spec[]>();
  for (const s of fits.result.specs ?? []) groups.set(s.brand_fa, [...(groups.get(s.brand_fa) ?? []), s]);
  return (
    <div className="flex flex-col gap-8">
      <div>
        <p className="eyebrow">با بودجه</p>
        <h1 className="m-0 text-[28px] font-bold">تا {sayMillions(n)} تومان</h1>
        <p className="mt-3 mb-0 text-[15px] leading-8 text-ink-2 max-w-[62ch]">
          {total > 0 ? <>{faNum(total)} خودرو در نمایه هست که دست‌کم یک آگهی‌شان به این بودجه می‌رسد.</> : 'با این بودجه خودرویی در نمایه پیدا نکردیم.'}
          {extra > 0 && <> با ده درصد بیشتر، <Link href={`/budget/${more}`}>{faNum(extra)} خودروی دیگر</Link> هم اضافه می‌شود.</>}
        </p>
      </div>
      {[...groups].sort((a, b) => b[1].length - a[1].length).map(([brand, list]) => (
        <section key={brand}>
          <h2 className="m-0 mb-3 text-[18px] font-bold">{brand}</h2>
          <div className="grid gap-3 md:grid-cols-2">{list.map((s) => <SpecCard key={s.key} spec={s} />)}</div>
        </section>
      ))}
      <BudgetEntry />
    </div>
  );
}
