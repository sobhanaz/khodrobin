'use client';

import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { Note } from '@/components/account/Form';
import { account, accountJson, useAccount } from '@/lib/account';
import { faNum } from '@/lib/format';
import { market, type MarketStats } from '@/lib/market';

interface Summary { counts: Record<string, number>; mail: { configured: boolean } }
interface Row {
  id: number; email: string; created_at: string;
  verified?: boolean; is_admin?: boolean; last_login_at?: string | null;
  confirmed_at?: string | null; unsubscribed_at?: string | null;
}

const COUNTS: [string, string][] = [
  ['users', 'حساب'], ['verified', 'ایمیل تأییدشده'], ['saved_searches', 'جست‌وجوی نگه‌داشته'], ['active_sessions', 'نشست باز'],
  ['unread_contact', 'پیام نخوانده'], ['subscribers', 'نشانی خبرنامه'], ['subscribers_confirmed', 'مجاز به ارسال'],
];
const DAY = new Intl.DateTimeFormat('fa-IR', { dateStyle: 'short' });
const PAGE = 20;

/** Who confirmed and then left is one who left: read the other way round, an
 *  address that asked to be let go looks like one that may be mailed. */
export function standing(r: Row): string {
  if (r.unsubscribed_at) return 'لغو کرده';
  if ('confirmed_at' in r) return r.confirmed_at ? 'تأییدشده' : 'در انتظار تأیید';
  return [r.verified ? 'تأییدشده' : 'تأییدنشده', r.is_admin ? 'مدیر' : ''].filter(Boolean).join(' · ');
}

function People({ title, path, field }: { title: string; path: string; field: string }) {
  const [at, setAt] = useState(0);
  const [got, setGot] = useState<{ rows: Row[]; total: number } | null>(null);
  useEffect(() => {
    accountJson<Record<string, unknown>>(`${path}?limit=${PAGE}&offset=${at}`)
      .then((r) => setGot({ rows: (r[field] ?? []) as Row[], total: Number(r.total ?? 0) }), () => setGot({ rows: [], total: 0 }));
  }, [path, field, at]);
  return (
    <section className="panel overflow-x-auto">
      <h2 className="m-0 mb-3 text-[18px] font-bold">{title}{got && <span className="text-ink-3"> · {faNum(got.total)}</span>}</h2>
      <table className="w-full border-collapse text-[13.5px]">
        <thead><tr className="text-ink-3 text-start"><th className="p-2 text-start font-normal">ایمیل</th><th className="p-2 text-start font-normal">وضعیت</th><th className="p-2 text-start font-normal">از</th></tr></thead>
        <tbody>
          {got?.rows.map((r) => (
            <tr key={r.id} className="border-t border-line"><td className="p-2 num">{r.email}</td><td className="p-2">{standing(r)}</td><td className="p-2 fig">{DAY.format(new Date(r.created_at))}</td></tr>
          ))}
        </tbody>
      </table>
      {got && got.total > PAGE && (
        <div className="mt-3 flex gap-2">
          <button type="button" className="btn" disabled={at === 0} onClick={() => setAt(at - PAGE)}>قبلی</button>
          <button type="button" className="btn" disabled={at + PAGE >= got.total} onClick={() => setAt(at + PAGE)}>بعدی</button>
        </div>
      )}
    </section>
  );
}

export default function AdminConsole() {
  const { user, ready } = useAccount();
  const router = useRouter();
  const [sum, setSum] = useState<Summary | null>(null);
  const [stats, setStats] = useState<MarketStats | null>(null);
  const [said, setSaid] = useState('');
  useEffect(() => {
    if (!ready) return;
    if (!user) { router.replace('/login?next=/admin'); return; }
    // A reader who is no operator is answered 404, as an address that is not there.
    accountJson<Summary>('/admin/summary').then(setSum, () => setSaid('این صفحه فقط برای حساب مدیر است.'));
    market<MarketStats>('/stats').then(setStats, () => {});
  }, [ready, user, router]);
  if (said) return <Note tone="warn">{said}</Note>;
  if (!sum) return <p className="text-ink-3">در حال خواندن…</p>;
  const hours = stats ? Math.round((Date.now() - Date.parse(stats.built_at)) / 36e5) : null;
  return (
    <div className="flex flex-col gap-6">
      <h1 className="m-0 text-[28px] font-bold">مدیریت</h1>
      {!sum.mail.configured && <Note tone="warn">سرویس ایمیل تنظیم نشده؛ لینک تأیید و هشدار قیمت فرستاده نمی‌شود.</Note>}
      {hours !== null && hours > 6 && <Note tone="warn">نمایه {faNum(hours)} ساعت است تازه نشده؛ دو دور جمع‌آوری جا افتاده.</Note>}
      <div className="grid tiles grid-cols-2 md:grid-cols-4">
        {[...COUNTS.map(([k, fa]) => [fa, sum.counts[k]] as const),
          ...(stats ? [['آگهی در نمایه', stats.stats.indexed], ['خودرو', stats.stats.specs], ['آگهی هشداردار', stats.stats.flagged_offers]] as const : []),
        ].map(([fa, n]) => (
          <div key={fa} className="p-4"><p className="m-0 fig text-[22px] font-bold">{faNum(n ?? 0)}</p><p className="m-0 text-[13px] text-ink-3">{fa}</p></div>
        ))}
      </div>
      <People title="حساب‌ها" path="/admin/users" field="users" />
      <People title="خبرنامه" path="/admin/subscribers" field="subscribers" />
      <button type="button" className="btn self-start" onClick={async () => {
        // The file sits behind the same door, so a plain link would arrive without a token.
        const url = URL.createObjectURL(await (await account('/admin/subscribers.csv')).blob());
        const a = Object.assign(document.createElement('a'), { href: url, download: `nurbala-subscribers-${new Date().toISOString().slice(0, 10)}.csv` });
        document.body.append(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 0);
      }}>خروجی CSV نشانی‌های مجاز</button>
    </div>
  );
}
