import Link from 'next/link';
import CarPhoto from '@/components/market/CarPhoto';
import { Median, PriceSpread, SourceLinks } from '@/components/market/Offers';
import { faNum } from '@/lib/format';
import { mileageBand, type Spec, specPath, specTitle } from '@/lib/market';

/* One car across every source that lists it. The whole answer to «همین را کجا
   ارزان‌تر می‌دهند؟» is on the card; the way to each offer is one link from it. */
export default function SpecCard({ spec }: { spec: Spec }) {
  const band = mileageBand(spec);
  return (
    <article className="panel !p-4 flex flex-col gap-4" data-spec={spec.key}>
      <div className="flex gap-4">
        <CarPhoto src={spec.image} alt="" className="w-[104px] shrink-0" />
        <div className="min-w-0 grow">
          <h3 className="m-0 text-[16px] font-bold leading-7">
            <Link href={specPath(spec.key)} className="text-ink no-underline hover:text-accent">{specTitle(spec)}</Link>
          </h3>
          <p className="m-0 mt-1 text-[12.5px] text-ink-3 leading-6">
            {faNum(spec.offer_count)} آگهی در {faNum(spec.source_count)} سایت{band ? ` · ${band}` : ''}
            {spec.flag_count > 0 && <span className="text-warn"> · {faNum(spec.flag_count)} هشدار</span>}
          </p>
          <div className="mt-2"><Median spec={spec} /></div>
        </div>
      </div>
      <PriceSpread spec={spec} />
      <SourceLinks spec={spec} />
    </article>
  );
}
