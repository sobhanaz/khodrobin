import Link from 'next/link';
import { OfferRow, PriceSpread } from '@/components/market/Offers';
import { faNum, toman } from '@/lib/format';
import { type Lookup, specPath, specTitle, vsMedian } from '@/lib/market';

/* Where one listing stands among every offer for the same car. Every figure is
   the index's own; nothing is worked out here. */
export default function LookupResult({ r }: { r: Lookup }) {
  const gap = vsMedian(r.offer.vs_median_pct, r.spec.median_reliable);
  const over = Math.round(r.overpay_pct ?? 0);
  const cheaper = r.spec.offers.filter((o) => o.url !== r.offer.url && o.price < r.offer.price).slice(0, 4);
  return (
    <div className="flex flex-col gap-4">
      <h3 className="m-0 text-[17px] font-bold">
        <Link href={specPath(r.spec.key)} className="text-ink">{specTitle(r.spec)}</Link>
      </h3>
      <div className="flex flex-wrap gap-x-10 gap-y-3">
        <div>
          <p className="m-0 text-[12px] text-ink-3">این آگهی</p>
          <p className="m-0 fig text-[22px] font-bold">{toman(r.offer.price)}</p>
        </div>
        {r.spec.median_reliable && (
          <div>
            <p className="m-0 text-[12px] text-ink-3">میانه‌ی {faNum(r.spec.offer_count)} آگهی</p>
            <p className="m-0 fig text-[18px]">{toman(r.spec.median_price)}</p>
          </div>
        )}
      </div>
      <p className="m-0 text-[14px] leading-8 text-ink-2">
        {gap ? <b className="text-ink">{gap}</b> : 'کمتر از سه آگهی از این خودرو داریم، پس میانه‌ای برای مقایسه نیست'}
        {over >= 1 && ` · ${faNum(over)}٪ گران‌تر از ارزان‌ترین آگهی بی‌هشدار`}
        {' · '}{r.other_sources > 0 ? `در ${faNum(r.other_sources)} سایت دیگر هم آگهی شده` : 'فقط در همین سایت آگهی شده'}.
      </p>
      {r.spec.offer_count > 1 && <PriceSpread spec={r.spec} />}
      {cheaper.length > 0 ? (
        <div>
          <p className="eyebrow !mb-1">ارزان‌تر از این، برای همین خودرو</p>
          <ul className="m-0 p-0 list-none">{cheaper.map((o) => <OfferRow key={`${o.source}:${o.source_id}`} offer={o} reliable={r.spec.median_reliable} />)}</ul>
        </div>
      ) : r.spec.offer_count > 1 && <p className="m-0 text-[13px] text-ink-3">آگهی ارزان‌تری برای این خودرو پیدا نکردیم.</p>}
    </div>
  );
}
