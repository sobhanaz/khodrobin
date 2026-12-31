'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useState } from 'react';
import { Field, Note } from '@/components/account/Form';
import { account, accountJson, logout, useAccount } from '@/lib/account';
import { faNum, toman } from '@/lib/format';

export interface SavedSearch {
  id: number; label: string | null; query: string; alert_pct: number | null; last_median: number | null;
}

/** Saved searches, and the alert that reads each one again after every crawl. */
export default function AccountPanel() {
  const { user, ready } = useAccount();
  const router = useRouter();
  const [list, setList] = useState<SavedSearch[] | null>(null);
  const [q, setQ] = useState('');
  const [label, setLabel] = useState('');
  const [alert, setAlert] = useState(false);
  const [pct, setPct] = useState(5);
  const [said, setSaid] = useState('');

  const load = useCallback(() => accountJson<{ searches: SavedSearch[] | null }>('/searches')
    .then((r) => setList(r.searches ?? []), (e: Error) => setSaid(e.message)), []);
  useEffect(() => {
    if (!ready) return;
    if (user) void load(); else router.replace('/login?next=/account');
  }, [ready, user, load, router]);

  if (!user) return <p className="text-ink-3">در حال خواندن…</p>;
  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow num !text-[13px]">{user.email}</p>
          <h1 className="m-0 text-[28px] font-bold">حساب من</h1>
        </div>
        <div className="flex gap-2">
          {user.admin && <Link href="/admin" className="btn no-underline">مدیریت</Link>}
          <button type="button" className="btn" onClick={() => void logout()}>خروج</button>
        </div>
      </div>
      {!user.verified && <Note tone="warn">ایمیلت هنوز تأیید نشده؛ برای هشدار قیمت لازم است. لینک یا <Link href="/verify">کد شش‌رقمی</Link> در ایمیلت است.</Note>}
      <form className="panel flex flex-col gap-4" onSubmit={async (e) => {
        e.preventDefault();
        setSaid('');
        try {
          await account('/searches', 'POST', { query: q.trim(), ...(label.trim() ? { label: label.trim() } : {}), ...(alert ? { alert_pct: pct } : {}) });
          setQ(''); setLabel(''); setAlert(false);
          await load();
        } catch (x) {
          setSaid((x as Error).message);
        }
      }}>
        <h2 className="m-0 text-[18px] font-bold">یک جست‌وجو را نگه دار</h2>
        <Field id="a-q" label="جمله‌ی جست‌وجو" value={q} onChange={setQ} hint="مثلاً «پژو ۲۰۶ زیر ۱.۵ میلیارد»" />
        <Field id="a-l" label="نامش (اختیاری)" value={label} onChange={setLabel} />
        <label className="flex min-h-[44px] items-center gap-3 text-[14px]">
          <input type="checkbox" checked={alert} disabled={!user.verified} onChange={(e) => setAlert(e.target.checked)} className="size-5 accent-[var(--accent)]" />
          وقتی میانه‌ی قیمت جابه‌جا شد ایمیل بزن
        </label>
        {alert && (
          <label className="flex items-center gap-3 text-[14px] text-ink-2">از
            <input type="range" min={1} max={50} value={pct} onChange={(e) => setPct(Number(e.target.value))} className="grow accent-[var(--accent)]" />
            <b className="fig text-ink">{faNum(pct)}٪</b>
          </label>
        )}
        {said && <Note tone="bad">{said}</Note>}
        <button type="submit" className="btn-solid self-start" disabled={!q.trim()}>نگه دار</button>
      </form>
      <section>
        <h2 className="m-0 mb-3 text-[18px] font-bold">جست‌وجوهای من</h2>
        {list?.length === 0 && <p className="panel m-0 text-[14px] text-ink-2">هنوز چیزی نگه نداشته‌ای.</p>}
        <ul className="m-0 p-0 list-none flex flex-col tiles">
          {list?.map((s) => (
            <li key={s.id} className="p-4 flex flex-wrap items-center gap-x-6 gap-y-2">
              <div className="grow">
                <Link href={`/search?q=${encodeURIComponent(s.query)}`} className="text-[16px] font-bold text-ink">{s.label || s.query}</Link>
                <p className="m-0 mt-1 text-[13px] text-ink-3">
                  {s.alert_pct ? `هشدار از ${faNum(s.alert_pct)}٪ جابه‌جایی` : 'بدون هشدار'}
                  {s.last_median ? ` · آخرین میانه ${toman(s.last_median)}` : ''}
                </p>
              </div>
              <button type="button" className="btn" onClick={() => account(`/searches/${s.id}`, 'DELETE').then(load, (e: Error) => setSaid(e.message))}>حذف</button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
