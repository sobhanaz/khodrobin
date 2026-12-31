import { faNum, km, toman } from '@/lib/format';
import { bestBySource, type Offer, type Spec, vsMedian } from '@/lib/market';

/* What a spec's offers are drawn with, on its page and on its card. No state and
   no request: everything here is a view of what the index sent. */

/** Every offer at its place between the cheapest and the dearest, the median
 *  taller. A distribution, not a progress bar: one price is one tick in the middle. */
export function PriceSpread({ spec }: { spec: Spec }) {
  const span = spec.max_price - spec.min_price;
  const at = (p: number) => `${span > 0 ? Math.min(100, Math.max(0, ((p - spec.min_price) / span) * 100)) : 50}%`;
  return (
    <div>
      <div className="relative h-7" dir="ltr" role="img"
           aria-label={`از ${toman(spec.min_price)} تا ${toman(spec.max_price)}`}>
        <span className="absolute inset-x-0 top-[13px] h-[2px] rounded-full bg-line-2" />
        {spec.offers.filter((o) => !o.flags?.length).map((o) => (
          <span key={`${o.source}:${o.source_id}`} style={{ left: at(o.price) }}
                className="absolute top-[8px] h-3 w-[3px] -translate-x-1/2 rounded-full bg-ink-3" />
        ))}
        {spec.median_reliable && (
          <span style={{ left: at(spec.median_price) }}
                className="absolute top-[2px] h-6 w-[4px] -translate-x-1/2 rounded-full bg-accent" />
        )}
      </div>
      <div className="flex justify-between text-[12px] text-ink-3 fig" dir="ltr">
        <bdi dir="rtl">{toman(spec.min_price)}</bdi>
        {span > 0 && <bdi dir="rtl">{toman(spec.max_price)}</bdi>}
      </div>
    </div>
  );
}

/** The median, or the plain statement that there is none to quote. */
export function Median({ spec, big = false }: { spec: Spec; big?: boolean }) {
  return spec.median_reliable ? (
    <div>
      <p className="m-0 text-[12px] text-ink-3">میانه‌ی {faNum(spec.offer_count)} آگهی</p>
      <p className={`m-0 fig font-bold ${big ? 'text-[26px]' : 'text-[18px]'}`}>{toman(spec.median_price)}</p>
    </div>
  ) : (
    <div>
      <p className="m-0 text-[12px] text-ink-3">کمتر از سه آگهی؛ میانه‌ای نیست</p>
      <p className={`m-0 fig font-bold ${big ? 'text-[26px]' : 'text-[18px]'}`}>از {toman(spec.min_price)}</p>
    </div>
  );
}

/** The cheapest offer of each source, each a link to its own page. */
export function SourceLinks({ spec }: { spec: Spec }) {
  return (
    <ul className="m-0 p-0 list-none flex flex-wrap gap-2">
      {bestBySource(spec).map((o) => (
        <li key={o.source}>
          <a href={o.url} target="_blank" rel="noopener noreferrer nofollow"
             className="inline-flex min-h-[36px] items-center gap-1.5 rounded-full border border-line px-3 text-[12.5px]
                        text-ink-2 no-underline hover:border-accent hover:text-ink">
            {o.source_fa} <b className="fig font-medium text-ink">{faNum(o.price / 1e6)} میلیون</b> ↗
          </a>
        </li>
      ))}
    </ul>
  );
}

export function OfferRow({ offer, reliable }: { offer: Offer; reliable: boolean }) {
  const gap = vsMedian(offer.vs_median_pct, reliable);
  return (
    <li className="py-3 border-b border-line last:border-0">
      <div className="flex flex-wrap items-baseline justify-between gap-x-5 gap-y-1">
        <a href={offer.url} target="_blank" rel="noopener noreferrer nofollow" className="text-[14px] text-ink">
          {offer.source_fa} ↗
          <span className="text-ink-3 text-[13px]"> · {offer.mileage_km == null ? 'کارکرد ثبت‌نشده' : km(offer.mileage_km)}
            {offer.city ? ` · ${offer.city}` : ''}</span>
        </a>
        <span className="flex items-baseline gap-3">
          {gap && <span className="text-[12.5px] text-ink-3">{gap}</span>}
          <b className="fig text-[15px]">{toman(offer.price)}</b>
        </span>
      </div>
      {offer.flags?.map((f) => (
        <p key={f.code} className="m-0 mt-2 rounded-xl bg-warn-soft px-3 py-2 text-[12.5px] leading-6 text-warn">⚑ {f.message}</p>
      ))}
    </li>
  );
}
