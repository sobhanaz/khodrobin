'use client';

import { useEffect, useState } from 'react';
import { faNum, toman } from '@/lib/format';
import { market, MarketError } from '@/lib/market';

interface Point { t: string; median: number; offers: number }

const DAY = new Intl.DateTimeFormat('fa-IR', { day: 'numeric', month: 'long' });

/* The median of this car's asking prices after each crawl, only where three
   offers or more stood behind it. Time runs right to left, as the page reads, and
   by the clock, not by the count: a crawl that had no median leaves its gap. */
export function HistoryChart({ points }: { points: Point[] }) {
  if (points.length === 0) {
    return <p className="m-0 text-[14px] leading-8 text-ink-2">هنوز میانه‌ای برای این خودرو ثبت نشده؛ با هر دور جمع‌آوری کامل‌تر می‌شود.</p>;
  }
  const last = points[points.length - 1];
  const ms = points.map((p) => Date.parse(p.t));
  const lo = Math.min(...points.map((p) => p.median)), hi = Math.max(...points.map((p) => p.median));
  const t0 = Math.min(...ms), span = Math.max(...ms) - t0;
  const xy = points.map((p, i) => [100 - (span ? ((ms[i] - t0) / span) * 100 : 50), hi > lo ? 8 + (1 - (p.median - lo) / (hi - lo)) * 84 : 50]);
  return (
    <figure className="m-0">
      <p className="m-0 text-[14px] text-ink-2">
        آخرین میانه: <b className="fig text-ink">{toman(last.median)}</b> از {faNum(last.offers)} آگهی، {DAY.format(new Date(last.t))}
      </p>
      {points.length > 1 && (
        <>
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="mt-4 h-28 w-full overflow-visible" role="img"
               aria-label={`میانه از ${toman(lo)} تا ${toman(hi)} در ${faNum(points.length)} ثبت`}>
            <polyline points={xy.map((p) => p.join(',')).join(' ')} fill="none" stroke="var(--accent)" strokeWidth="2.5"
                      vectorEffect="non-scaling-stroke" strokeLinejoin="round" strokeLinecap="round" />
          </svg>
          <div className="mt-1 flex justify-between text-[12px] text-ink-3">
            <span>{DAY.format(new Date(points[0].t))}</span><span>{DAY.format(new Date(last.t))}</span>
          </div>
        </>
      )}
      <figcaption className="mt-3 text-[12.5px] leading-6 text-ink-3">
        میانه‌ی قیمت پیشنهادی آگهی‌هاست، نه قیمت معامله، و فقط جایی ثبت می‌شود که دست‌کم سه آگهی پشتش باشد.
      </figcaption>
    </figure>
  );
}

export default function PriceHistory({ specKey }: { specKey: string }) {
  const [points, setPoints] = useState<Point[] | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    market<{ points: Point[] | null }>(`/history/${specKey}`)
      .then((r) => setPoints([...(r.points ?? [])].sort((a, b) => a.t.localeCompare(b.t))))
      // 404 is «nothing recorded»; anything else is «we could not ask», and says so.
      .catch((e) => (e instanceof MarketError && e.status === 404 ? setPoints([]) : setFailed(true)));
  }, [specKey]);
  if (failed) return <p className="m-0 text-[14px] text-ink-3">نمودار قیمت فعلاً در دسترس نیست.</p>;
  return points ? <HistoryChart points={points} /> : <p className="m-0 text-[14px] text-ink-3">در حال خواندن…</p>;
}
