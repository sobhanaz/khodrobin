'use client';

import { useEffect, useState } from 'react';
import LookupResult from '@/components/market/LookupResult';
import { type Lookup, lookupListing } from '@/lib/market';

/* A listing's file, told what the same car is asked for elsewhere. Drawn only
   where the index holds the listing; a file without it is as complete as it was. */
export default function ElsewhereForListing({ url }: { url: string }) {
  const [r, setR] = useState<Lookup | null>(null);
  useEffect(() => {
    let live = true;
    lookupListing(url).then((x) => { if (live) setR(x); }).catch(() => {});
    return () => { live = false; };
  }, [url]);
  return r && (
    <section className="panel" data-market="elsewhere">
      <p className="eyebrow">همین خودرو در سایت‌های دیگر</p>
      <LookupResult r={r} />
    </section>
  );
}
