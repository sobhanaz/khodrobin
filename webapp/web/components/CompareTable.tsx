'use client';

import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import { useEffect, useState } from 'react';
import {
  ApiError, api, type CompareResponse, type EvidenceItem, type Fault,
  type ScoredItem, termLabel,
} from '@/lib/api';
import {
  NOT_A_CAR_FA, askingPrice, classLabel, faNum, faPlain, fixed,
  isAppraisalRow, isVehicleClass, km, modelLabel, odometer, provinceLabel,
  toman,
} from '@/lib/format';
import TechDetail from '@/components/TechDetail';

/* Side by side, with every term kept apart.
 *
 * The comparison table this one argues against shows price and calls the
 * smallest number the winner. Here the cheapest car and the best opportunity
 * are separate rows, and they routinely disagree — because the opportunity is
 * the estimate minus the price minus the expected cost of the damage, and a
 * cheap car with a high risk figure loses the difference back.
 *
 * "Best in row" is marked, never "best overall". There is no such column: the
 * winner depends on the six weights, which the user set on the results page.
 */

type Metric = {
  key: string;
  fa: string;
  get: (r: ScoredItem) => number;
  fmt: (n: number) => string;
  better: 'high' | 'low';
  hint?: string;
  /* A bare signed decimal is a left-to-right run; a Persian phrase carrying
     a number is not. See the `.num` / `.fig` note in globals.css. */
  ltr?: boolean;
};

const METRICS: Metric[] = [
  { key: 'ask', fa: 'قیمت پیشنهادی', get: (r) => r.asking_price_toman,
    fmt: toman, better: 'low' },
  { key: 'est', fa: 'برآورد محافظه‌کارانه', get: (r) => r.estimate_toman,
    fmt: toman, better: 'high' },
  { key: 'dmg', fa: 'هزینه‌ی انتظاری خسارت', get: (r) => r.expected_damage_toman,
    fmt: toman, better: 'low', hint: 'از صرفه کم می‌شود، در آن ضرب نمی‌شود' },
  { key: 'opp', fa: 'صرفه', get: (r) => r.opportunity_toman,
    fmt: (n) => `${n >= 0 ? '+' : '−'} ${toman(Math.abs(n))}`, better: 'high',
    hint: 'برآورد − قیمت − خسارت' },
  { key: 'km', fa: 'کارکرد', get: (r) => r.mileage_km, fmt: km, better: 'low' },
  { key: 'year', fa: 'مدل', get: (r) => r.year_jalali, fmt: faPlain,
    better: 'high' },
  { key: 'score', fa: 'امتیاز کل', get: (r) => r.score,
    fmt: fixed, better: 'high', ltr: true },
];

/* The evidence table, drawn from what compare returned and nothing else.
 *
 * Pure and exported for the same reason as `ListingFile` in CarDetail: the
 * guard renders it with the API's real answer. A row that is not a car
 * stays in the table — compare was asked about it, and dropping it without
 * a word is what the API used to do — and says what it is in its first
 * cell, in the same sentence the detail page uses. Its province is said as
 * the detail page says it, with how it was known (D81). */
export function EvidenceRows({ evidence }: { evidence: EvidenceItem[] }) {
  return (
    <div className="border border-line bg-surface rounded-2xl
                    overflow-x-auto">
      <table className="w-full border-collapse text-[13px] min-w-[520px]">
        <thead>
          <tr className="text-ink-3 text-[11.5px]">
            {['خودرو', 'مدل', 'کارکرد', 'قیمت پیشنهادی', 'استان'].map((h) => (
              <th key={h} className="text-right font-normal px-4 py-2.5
                                     border-b border-line">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {evidence.map((r) => (
            <tr key={r.id} data-listing={r.id}>
              <td className="px-4 py-2.5 border-b border-line">
                {modelLabel(r.model_key)}
                {!isVehicleClass(r.product_class) && (
                  <span className="block mt-0.5 text-[11.5px] text-bad">
                    {classLabel(r.product_class)} — {NOT_A_CAR_FA}
                  </span>
                )}
              </td>
              <td className="px-4 py-2.5 border-b border-line fig">
                {faPlain(r.year_jalali)}
              </td>
              <td className="px-4 py-2.5 border-b border-line fig">
                {odometer(r.mileage_km, r.mileage_status, isAppraisalRow(r))}
              </td>
              <td className="px-4 py-2.5 border-b border-line fig">
                {askingPrice(r.asking_price_toman,
                             r.price_status, r.price_kind)}
              </td>
              <td className="px-4 py-2.5 border-b border-line"
                  data-cell="province">
                {provinceLabel(r.province, r.province_source)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function CompareTable() {
  const params = useSearchParams();
  const ids = (params.get('ids') ?? '').split(',').map((s) => s.trim())
    .filter(Boolean);
  const q = params.get('q') ?? 'خودرو';

  const [data, setData] = useState<CompareResponse | null>(null);
  const [blocked, setBlocked] = useState<Fault | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!ids.length) return;
    let alive = true;
    api.compare(ids, q)
      .then((r) => { if (alive) setData(r); })
      .catch((e) => {
        if (!alive) return;
        // A 404 from this API is a typed response carrying the envelope, so
        // the reason is a code and a Persian sentence. `err` is only for a
        // reply that did not come from this API at all.
        if (e instanceof ApiError && e.fault) setBlocked(e.fault);
        else setErr(String(e?.message ?? e));
      });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.toString()]);

  if (!ids.length) {
    return (
      <div className="panel">
        <p className="eyebrow">مقایسه</p>
        <p className="m-0 text-[14px] text-ink-2">
          خودرویی انتخاب نشده. در پرونده‌ی هر آگهی «نشان کن» را بزن، بعد از صفحه‌ی
          نشان‌شده‌ها تا چهار آگهی را کنار هم ببین.
        </p>
        <Link href="/saved" className="btn mt-4 inline-block">
          نشان‌شده‌ها
        </Link>
      </div>
    );
  }

  if (blocked) {
    return (
      <div className="panel border-bad">
        <div className="flex items-center gap-3 flex-wrap mb-3">
          <span className="chip border-bad text-bad bg-bad-soft">
            NOT SERVED
          </span>
          <p className="eyebrow !mb-0">
            {blocked.code === 'COMPARE_IDS_NOT_FOUND'
              ? 'این شناسه‌ها در پیکره‌ی جاری نیستند'
              : 'مقایسه‌ای ممکن نیست، چون پیکره‌ای خوانده نشده'}
          </p>
        </div>
        <p className="m-0 text-[15px] leading-[1.95] max-w-[62ch]">
          {blocked.fa}
        </p>
        <TechDetail message={blocked.message} />
        <Link href="/search" className="btn mt-4 inline-block">
          برگرد به جست‌وجو
        </Link>
      </div>
    );
  }

  if (err) {
    return (
      <div className="panel border-bad">
        <p className="eyebrow !text-bad">پاسخی نرسید</p>
        <p className="m-0 text-[14px] text-ink-2 max-w-[62ch]">
          سرویس جواب نداد یا جوابی داد که از این API نبود، پس دربارهٔ این
          خودروها هیچ چیزی نمی‌دانیم.
        </p>
        <TechDetail message={err} />
      </div>
    );
  }

  if (!data) {
    return <div className="panel text-ink-3 text-[13.5px]">در حال بارگذاری…</div>;
  }

  if (!data.status.served) {
    /* Two reasons reach this screen and they are not the same sentence.
     *
     * The page used to state one of them in hardcoded prose — "there is no
     * accepted estimator" — which is right when a corpus WAS read and false
     * when none was: with `NURBALA_RUN` naming a run that is not on disk, this
     * told the reader the estimator was the problem while the actual problem
     * was that nothing had been loaded at all. So the reason is read off the
     * fault, and the hardcoded sentence survives only as the fallback for a
     * refusal that arrives without one. */
    const broken = data.status.kind === 'UNUSABLE';
    return (
      <div className="flex flex-col gap-5">
        <section className="panel border-bad">
          <div className="flex items-center gap-3 flex-wrap mb-3">
            {/* The fault code lives in the header badge, which is on every
                screen. Here the chip says what happened to THIS request. */}
            <span className="chip border-bad text-bad bg-bad-soft">
              NOT SERVED
            </span>
            <p className="eyebrow !mb-0">
              {broken ? 'پیکره‌ای برای مقایسه خوانده نشده'
                : 'مقایسه‌ی تصمیمی سرو نمی‌شود'}
            </p>
          </div>
          <p className="m-0 text-[14px] leading-[1.95] max-w-[62ch]">
            {data.fault?.fa
              ?? 'مقایسه‌ی این خودروها روی محورهایی مثل صرفه و ریسک به '
               + 'برآوردگری نیاز دارد که روی همین پیکره پذیرفته شده باشد. '
               + 'چنین برآوردگری وجود ندارد، پس فقط آنچه از خود آگهی‌ها '
               + 'استخراج شده نمایش داده می‌شود.'}
          </p>
          {data.fault?.message && (
            <TechDetail message={data.fault.message} />
          )}
        </section>

        {/* An empty table under a heading promising extracted fields reads as
            a loading failure, and on an UNUSABLE corpus it would also imply we
            looked and found nothing. Said instead. */}
        {data.evidence.length === 0 ? (
          <div className="panel text-[13px] text-ink-3 leading-7">
            {broken
              ? 'چیزی برای نشان‌دادن نیست چون هیچ آگهی‌ای خوانده نشده — نه '
                + 'اینکه این خودروها پیدا نشدند.'
              : 'هیچ‌کدام از این شناسه‌ها در پیکره‌ی جاری نبودند.'}
          </div>
        ) : (
        <EvidenceRows evidence={data.evidence} />
        )}
      </div>
    );
  }

  const rows = data.rows;
  const termKeys = Array.from(
    new Set(rows.flatMap((r) => Object.keys(r.terms ?? {}))));

  return (
    <div className="flex flex-col gap-5">
      <div>
        <p className="eyebrow">مقایسه‌ی <span className="fig">
          {faPlain(rows.length)}</span> خودرو</p>
        <h2 className="m-0 text-[24px] font-bold">
          ارزان‌ترین ستون، لزوماً بهترین ستون نیست
        </h2>
        <p className="mt-2 mb-0 text-[13px] text-ink-3 max-w-[70ch]">
          نشانه‌ی ✓ یعنی بهترین مقدار در همان سطر — نه بهترین خودرو. «بهترین
          خودرو» به وزن‌هایی بستگی دارد که خودت در صفحه‌ی نتایج تنظیم کردی.
        </p>
      </div>

      <div className="border border-line bg-surface rounded-2xl
                      overflow-x-auto">
        <table className="w-full border-collapse text-[13px]
                          min-w-[620px]">
          <thead>
            <tr>
              <th className="text-right font-normal text-[11.5px] text-ink-3
                             px-4 py-3 border-b border-line
                             sticky right-0 bg-surface">شاخص</th>
              {rows.map((r) => (
                <th key={r.id} className="text-right px-4 py-3 border-b
                                          border-line align-top">
                  <div className="font-medium text-[14px]">
                    {modelLabel(r.model_key)}{' '}
                    {/* Isolated from the name — see CarDetail's heading. */}
                    <bdi className="fig text-ink-2">
                      {faPlain(r.year_jalali)}
                    </bdi>
                  </div>
                  {r.role_fa && (
                    <div className="text-[11.5px] text-accent mt-0.5">
                      {r.role_fa}
                    </div>
                  )}
                  {/* Two 206s of the same year are indistinguishable by
                      heading alone, which makes a comparison table useless
                      exactly when it is most needed. */}
                  <div className="num text-[11px] text-ink-3 mt-0.5">
                    {r.id}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {METRICS.map((m) => {
              const vals = rows.map(m.get);
              const best = m.better === 'high'
                ? Math.max(...vals) : Math.min(...vals);
              return (
                <tr key={m.key}>
                  <th className="text-right font-normal px-4 py-3 border-b
                                 border-line align-top sticky right-0
                                 bg-surface">
                    <div className="text-[12.5px] text-ink-2">{m.fa}</div>
                    {m.hint && (
                      <div className="text-[11px] text-ink-3 mt-0.5">
                        {m.hint}
                      </div>
                    )}
                  </th>
                  {rows.map((r, i) => {
                    const win = vals[i] === best;
                    return (
                      <td key={r.id}
                          className={`px-4 py-3 border-b border-line
                                      ${win ? 'text-accent font-medium' : ''}`}>
                        {/* The tick stays OUTSIDE the value's span. Inside an
                            LTR-isolated run it lands after the digits instead
                            of at the cell's reading edge, so the ✓ column
                            stops lining up down the table. */}
                        <span className={m.ltr ? 'num' : 'fig'}>
                          {m.fmt(vals[i])}
                        </span>
                        {win && <span className="mr-1.5">✓</span>}
                      </td>
                    );
                  })}
                </tr>
              );
            })}

            {termKeys.map((k) => {
              const vals = rows.map((r) => r.terms?.[k] ?? 0);
              const best = Math.max(...vals);
              return (
                <tr key={`t-${k}`}>
                  <th className="text-right font-normal px-4 py-2.5 border-b
                                 border-line sticky right-0 bg-surface">
                    <span className="text-[12px] text-ink-3">
                      سهم {termLabel(k)}
                    </span>
                  </th>
                  {rows.map((r, i) => (
                    <td key={r.id}
                        className={`px-4 py-2.5 border-b border-line num
                                    text-[12px] ${
                          vals[i] === best ? 'text-accent' : 'text-ink-3'}`}>
                      {vals[i] >= 0
                        ? `+${Math.abs(vals[i]).toFixed(3)}` : fixed(vals[i])}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <p className="m-0 text-[12.5px] text-ink-3">
        پیکره: {data.corpus.label_fa} · <span className="fig">
        {faNum(data.corpus.rows)}</span> ردیف · <span className="num">
        {data.corpus.source}</span>
      </p>
    </div>
  );
}
