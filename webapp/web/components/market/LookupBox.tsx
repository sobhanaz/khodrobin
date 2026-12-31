'use client';

import { useId, useState } from 'react';
import LookupResult from '@/components/market/LookupResult';
import { type Lookup, lookupListing, MarketError } from '@/lib/market';

/* The other way in: not a question but a listing somebody already has open. The
   link is read for its source and its id and answered from the index; the page it
   names is never fetched. */
export default function LookupBox() {
  const id = useId();
  const [url, setUrl] = useState('');
  const [busy, setBusy] = useState(false);
  const [got, setGot] = useState<Lookup | null>(null);
  const [said, setSaid] = useState('');

  async function ask(raw: string) {
    const u = raw.trim();
    if (!u || busy) return;
    setBusy(true); setGot(null); setSaid('');
    try {
      setGot(await lookupListing(u));
    } catch (e) {
      setSaid((e instanceof MarketError && e.fa) || 'ارتباط برقرار نشد؛ یک لحظه بعد دوباره امتحان کن.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-labelledby={`${id}-h`}>
      <h2 id={`${id}-h`} className="m-0 text-[20px] font-bold">آگهی‌ای باز داری؟ نور بالا بزن</h2>
      <p className="mt-2 mb-4 text-[14px] leading-8 text-ink-2 max-w-[62ch]">
        لینکش را بچسبان تا همه‌ی آگهی‌های همین خودرو را کنارش بگذاریم و ببینی قیمتش کجای بقیه ایستاده.
      </p>
      <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); void ask(url); }}>
        <label htmlFor={id} className="sr-only">لینک آگهی</label>
        <input id={id} type="url" dir="ltr" inputMode="url" autoComplete="off" value={url} placeholder="https://divar.ir/v/…"
               aria-describedby={`${id}-n`} onChange={(e) => setUrl(e.target.value)}
               onPaste={(e) => {
                 const t = e.clipboardData.getData('text').trim();
                 if (t) { e.preventDefault(); setUrl(t); void ask(t); }
               }}
               className="flex-1 min-w-[240px] bg-ground border border-line rounded-2xl px-4 py-3 text-[14px] text-ink
                          placeholder:text-ink-3 focus:border-accent" />
        <button type="submit" className="btn-solid px-7" disabled={busy || !url.trim()}>{busy ? 'در حال بررسی…' : 'بررسی کن'}</button>
      </form>
      <p id={`${id}-n`} className="m-0 mt-2 text-[12.5px] text-ink-3">دیوار، باما، همراه‌مکانیک، خودرو۴۵ و شیپور را می‌شناسیم.</p>
      <div aria-live="polite">
        {said && <p className="m-0 mt-4 rounded-xl bg-warn-soft px-4 py-3 text-[14px] leading-7 text-warn">{said}</p>}
        {got && <div className="mt-5 border-t border-line pt-5"><LookupResult r={got} /></div>}
      </div>
    </section>
  );
}
