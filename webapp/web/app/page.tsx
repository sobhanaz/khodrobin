import Link from 'next/link';
import BudgetEntry from '@/components/market/BudgetEntry';
import LookupBox from '@/components/market/LookupBox';
import SpecCard from '@/components/market/SpecCard';
import SearchBox from '@/components/SearchBox';
import Subscribe from '@/components/account/Subscribe';
import { faNum } from '@/lib/format';
import { market, type MarketStats, marketSearch, SOURCE_NAMES } from '@/lib/market';

/* The landing page, drawn from the index as it stands.
 *
 * Every claim here is about the SYSTEM -- what it reads, counts and refuses --
 * and none is about the Iranian used-car market. That line is D36, and it has
 * been crossed nine times in this project's history, always in prose, always in a
 * place like this one. Where the index cannot be read, the parts that quote it are
 * left out rather than filled from memory. */

export const dynamic = 'force-dynamic';

const RULES = [
  { t: 'یک خودرو، همه‌ی آگهی‌ها', b: 'آگهی‌های یک برند، مدل، تیپ، گیربکس، سال و بازه‌ی کارکرد از پنج سایت زیر یک کارت می‌آیند، با واحد و سال یکسان‌شده. ارزان‌ترینِ هر سایت یک لمس فاصله دارد.' },
  { t: 'هرچه نفهمیم، می‌گوییم', b: 'پرسش را با جمله‌ی خودت بنویس. نوربالا بودجه، سال، کارکرد و خط قرمزها را بیرون می‌کشد و هرچه را نفهمیده باشد جدا نشان می‌دهد.' },
  { t: 'هشدار، نه اصلاح بی‌صدا', b: 'آگهی‌ای که «صفر کیلومتر» است و «گلگیر تعویض» دارد، یا قیمتش پیش‌پرداخت اقساط است، همان‌طور که هست می‌آید: با هشدار، ته فهرست، و بیرون از میانه‌ها.' },
  { t: 'جایی که شواهد کم است، سکوت', b: 'با کمتر از سه آگهی میانه‌ای گفته نمی‌شود، و تا برآوردگری از آزمون پذیرش عبور نکرده باشد خودروها رتبه‌بندی نمی‌شوند. این خطا نیست؛ خود محصول است.' },
];

function Count({ n, fa }: { n: number; fa: string }) {
  return <div className="p-5"><p className="m-0 fig text-[26px] font-bold text-ink">{faNum(n)}</p><p className="m-0 text-[13px] text-ink-3">{fa}</p></div>;
}

export default async function Home() {
  const [stats, sample] = await Promise.all([
    market<MarketStats>('/stats').then((r) => r.stats, () => null),
    marketSearch({ q: '', mode: 'relevant', limit: 24 }).then((r) => r.result.specs ?? [], () => []),
  ]);
  // The car best covered and least in doubt: the page should argue from its strongest case.
  const shown = sample.filter((s) => s.image && s.flag_count === 0 && s.median_reliable && s.source_count >= 3).slice(0, 2);
  return (
    <div className="flex flex-col gap-10">
      <section className="pt-4">
        <p className="eyebrow">نوربالا · خودروی کارکرده، با نور کافی</p>
        <h1 className="text-[32px] sm:text-[42px] font-bold leading-[1.35] m-0 max-w-[20ch] text-balance">
          ارزان‌ترین آگهی، بهترین معامله نیست.
        </h1>
        <p className="mt-4 mb-7 text-[17px] leading-[2] max-w-[58ch] text-ink-2">
          آگهی‌های پنج سایت را کنار هم می‌گذاریم و رویشان نور می‌اندازیم: همین خودرو کجا چند است،
          هر عدد از کجا آمده، و کجا چیزی با چیزی نمی‌خواند.
        </p>
        <SearchBox />
      </section>

      <LookupBox />

      {stats && (
        <section aria-label="نمایه، همین حالا">
          <div className="grid tiles grid-cols-2 md:grid-cols-4">
            <Count n={stats.indexed} fa="آگهی در نمایه" />
            <Count n={stats.specs} fa="خودرو با مشخصات یکسان" />
            <Count n={stats.multi_source_specs} fa="در بیش از یک سایت" />
            <Count n={stats.flagged_offers} fa="آگهی هشداردار" />
          </div>
          <p className="mt-3 mb-0 text-[12.5px] leading-7 text-ink-3">
            منبع‌ها: {stats.sources.map((s) => SOURCE_NAMES[s] ?? s).join('، ')}. هر سه ساعت یک دور تازه جمع می‌شود.
          </p>
        </section>
      )}

      {shown.length > 0 && (
        <section>
          <h2 className="m-0 mb-3 text-[20px] font-bold">یک خودرو، چند سایت، چند قیمت</h2>
          <div className="grid gap-3 md:grid-cols-2">{shown.map((s) => <SpecCard key={s.key} spec={s} />)}</div>
        </section>
      )}

      <BudgetEntry />

      <section>
        <h2 className="m-0 mb-3 text-[20px] font-bold">نوربالا چه می‌کند و چه نمی‌کند</h2>
        <div className="grid tiles sm:grid-cols-2">
          {RULES.map((p) => (
            <article key={p.t} className="p-6">
              <h3 className="text-[17px] font-bold m-0 mb-2 leading-8">{p.t}</h3>
              <p className="m-0 text-[14.5px] text-ink-2 leading-[2]">{p.b}</p>
            </article>
          ))}
        </div>
        <p className="mt-3 mb-0 text-[12.5px] text-ink-3 leading-7 max-w-[74ch]">
          پیش از هر درخواست robots.txt همان سایت خوانده و رعایت می‌شود. دور زدن ضدربات، حل کپچا و چرخاندن
          حساب در کار نیست، و شماره‌ی فروشنده هیچ‌وقت ذخیره یا نمایش داده نمی‌شود.{' '}
          <Link href="/how-it-works">چطور کار می‌کند ←</Link>
        </p>
      </section>

      <Subscribe />
    </div>
  );
}
