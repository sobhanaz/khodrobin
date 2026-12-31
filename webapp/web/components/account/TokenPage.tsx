'use client';

import { useSearchParams } from 'next/navigation';
import { type ReactNode, useEffect, useState } from 'react';
import { AccountShell, Note } from '@/components/account/Form';
import { accountJson } from '@/lib/account';

/* A page a mail's link opens: it hands the token in its address to the accounts
   service once and says what came of it. Leaving the list asks for no «are you
   sure»: who pressed it in the mail has decided. */
export default function TokenPage({ title, path, done, failed, noToken }: {
  title: string; path: string; done: ReactNode; failed: ReactNode; noToken?: ReactNode;
}) {
  const token = useSearchParams().get('token') ?? '';
  const [state, setState] = useState<'working' | 'ok' | 'failed'>('working');
  const [said, setSaid] = useState('');
  useEffect(() => {
    if (!token) { setState('failed'); setSaid('لینک کامل نیست.'); return; }
    accountJson(`${path}?token=${encodeURIComponent(token)}`)
      .then(() => setState('ok'))
      .catch((e: Error) => { setState('failed'); setSaid(e.message); });
  }, [path, token]);
  if (!token && noToken) return <AccountShell title={title}>{noToken}</AccountShell>;
  return (
    <AccountShell title={title}>
      {state === 'working' && <Note tone="good">در حال بررسی…</Note>}
      {state === 'ok' && <Note tone="good">{done}</Note>}
      {state === 'failed' && <Note tone="warn"><b>{said}</b><br />{failed}</Note>}
    </AccountShell>
  );
}
