import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { cache } from 'react';
import CallChecklist from '@/components/market/CallChecklist';
import CarPhoto from '@/components/market/CarPhoto';
import { Median, OfferRow, PriceSpread, SourceLinks } from '@/components/market/Offers';
import PriceHistory from '@/components/market/PriceHistory';
import SaveSpec from '@/components/market/SaveSpec';
import SpecCard from '@/components/market/SpecCard';
import WhyThis from '@/components/market/WhyThis';
import { faNum, toman } from '@/lib/format';
import { market, MarketError, marketSearch, mileageBand, type Spec, specPath, specTitle } from '@/lib/market';
import { siteUrl } from '@/lib/site';

/* One car: every offer for it, from every source. Drawn on the server, because a
   shared link and a search engine should both arrive at the answer and not at a
   page that is about to ask for it. A spec's key has six parts, so this route
   catches them all; one part is a single listing's file (../[id]). */

type Params = Promise<{ key: string[] }>;

const load = cache(async (key: string): Promise<Spec> => {
  try {
    return await market<Spec>(`/specs/${key}`);
  } catch (e) {
    if (e instanceof MarketError && e.status === 404) notFound();
    throw e;
  }
});

const keyOf = async (params: Params) => (await params).key.map(decodeURIComponent).join('/');

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const s = await load(await keyOf(params));
  const said = s.median_reliable ? `میانه‌ی ${faNum(s.offer_count)} آگهی: ${toman(s.median_price)}. ` : '';
  return {
    title: `${specTitle(s)}: همه‌ی آگهی‌ها — نوربالا`,
    description: `${said}ارزان‌ترین آگهی ${toman(s.min_price)}، از ${faNum(s.source_count)} سایت.`,
    alternates: { canonical: `${siteUrl()}${specPath(s.key)}` },
  };
}

async function similar(s: Spec): Promise<Spec[]> {
  const near = { q: '', mode: 'value', limit: 6, price_min: Math.round(s.median_price * 0.85), price_max: Math.round(s.median_price * 1.15) };
  const got = await marketSearch(near).catch(() => null);
  return (got?.result.specs ?? []).filter((x) => x.key !== s.key).slice(0, 2);
}

export default async function SpecPage({ params }: { params: Params }) {
  const s = await load(await keyOf(params));
  const others = await similar(s);
  const title = specTitle(s);
  const data = {
    '@context': 'https://schema.org', '@type': 'Car', name: title, brand: { '@type': 'Brand', name: s.brand_fa },
    model: s.model_fa || s.brand_fa, ...(s.image ? { image: s.image } : {}),
    // schema.org names no toman; the figures are in the unit the code names.
    offers: { '@type': 'AggregateOffer', priceCurrency: 'IRR', lowPrice: s.min_price * 10, highPrice: s.max_price * 10, offerCount: s.offer_count },
  };
  return (
    <div className="flex flex-col gap-8">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, '\\u003c') }} />
      <section className="grid gap-6 md:grid-cols-[260px_1fr]">
        <CarPhoto src={s.image} alt={title} />
        <div className="flex flex-col gap-4">
          <div>
            <p className="eyebrow !mb-1">{faNum(s.offer_count)} آگهی در {faNum(s.source_count)} سایت{mileageBand(s) ? ` · ${mileageBand(s)}` : ''}</p>
            <h1 className="m-0 text-[28px] font-bold leading-[1.45]">{title}</h1>
          </div>
          <Median spec={s} big />
          <PriceSpread spec={s} />
          <SourceLinks spec={s} />
          <div><SaveSpec spec={s} /></div>
        </div>
      </section>
      <section className="panel"><h2 className="m-0 mb-4 text-[18px] font-bold">قیمت در گذر زمان</h2><PriceHistory specKey={s.key} /></section>
      <section className="panel"><h2 className="m-0 mb-4 text-[18px] font-bold">چرا این گزینه؟</h2><WhyThis specKey={s.key} /></section>
      <section>
        <h2 className="m-0 mb-3 text-[18px] font-bold">همه‌ی آگهی‌ها</h2>
        <ul className="panel m-0 !py-2 list-none">
          {s.offers.map((o) => <OfferRow key={`${o.source}:${o.source_id}`} offer={o} reliable={s.median_reliable} />)}
        </ul>
        <p className="mt-3 mb-0 text-[12.5px] leading-7 text-ink-3">آگهی‌ها مال همان سایت‌هاست؛ شماره‌ی فروشنده در صفحه‌ی خود آگهی است.</p>
      </section>
      <section className="panel">
        <h2 className="m-0 mb-4 text-[18px] font-bold">پیش از تماس بپرس</h2>
        <CallChecklist offers={s.offers} />
        <p className="m-0 mt-4 text-[14px]"><Link href="/before-buying">هفت کار پیش از خرید ←</Link></p>
      </section>
      {others.length > 0 && (
        <section>
          <h2 className="m-0 mb-3 text-[18px] font-bold">با همین پول</h2>
          <div className="grid gap-3 md:grid-cols-2">{others.map((x) => <SpecCard key={x.key} spec={x} />)}</div>
        </section>
      )}
    </div>
  );
}
