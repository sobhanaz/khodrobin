'use client';

import { useEffect, useState } from 'react';
import SpecCard from '@/components/market/SpecCard';
import type { Filters } from '@/lib/api';
import { faNum } from '@/lib/format';
import { marketSearch, type Spec } from '@/lib/market';

/* The search's first answer: the same car, side by side in every source that has
   it. The evidence for each single listing follows it. The two readings of the
   sentence are independent, so a panel's constraint is handed over where both
   hold it, and where this one finds nothing the page simply begins with the other. */
export default function MarketMatches({ q, f }: { q: string; f: Filters }) {
  const [got, setGot] = useState<{ total: number; specs: Spec[] } | null>(null);
  useEffect(() => {
    let live = true;
    setGot(null);
    const p: Record<string, string | number> = { q, limit: 4 };
    for (const k of ['price_min', 'price_max', 'year_min', 'year_max'] as const) if (f[k] !== undefined) p[k] = f[k] as number;
    marketSearch(p).then((r) => { if (live) setGot(r.result); }).catch(() => {});
    return () => { live = false; };
  }, [q, f]);
  if (!got?.specs?.length) return null;
  return (
    <section data-market="matches">
      <p className="eyebrow">همین خودرو در چند سایت · {faNum(got.total)} خودرو</p>
      <div className="grid gap-3 md:grid-cols-2">
        {got.specs.map((s) => <SpecCard key={s.key} spec={s} />)}
      </div>
    </section>
  );
}
