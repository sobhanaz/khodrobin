'use client';

import { useState } from 'react';
import { Field, Note } from '@/components/account/Form';
import { accountJson, emailOk } from '@/lib/account';

export default function Subscribe() {
  const [email, setEmail] = useState('');
  const [state, setState] = useState<'' | 'busy' | 'sent' | 'failed'>('');
  return (
    <section className="panel" aria-labelledby="sub-h">
      <h2 id="sub-h" className="m-0 text-[20px] font-bold">خبر قابلیت‌های تازه</h2>
      {state === 'sent' ? <div className="mt-4"><Note tone="good">یک لینک تأیید فرستادیم. تا رویش نزنی در فهرست نیستی و چیزی نمی‌آید.</Note></div> : (
        <form className="mt-4 flex flex-wrap items-end gap-2" onSubmit={(e) => {
          e.preventDefault();
          setState('busy');
          accountJson('/subscribe', 'POST', { email: email.trim(), source: 'landing' }).then(() => setState('sent'), () => setState('failed'));
        }}>
          <div className="flex-1 min-w-[220px]"><Field id="sub-e" label="ایمیل" type="email" ltr autoComplete="email" value={email} onChange={setEmail} /></div>
          <button type="submit" className="btn min-h-[48px]" disabled={state === 'busy' || !emailOk(email)}>عضویت</button>
          {state === 'failed' && <Note tone="bad">فرستاده نشد. یک لحظه بعد دوباره امتحان کن.</Note>}
        </form>
      )}
      <p className="m-0 mt-3 text-[12.5px] leading-7 text-ink-3">پای هر ایمیل یک «لغو اشتراک» هست که با یک کلیک کار می‌کند. نشانی‌ات را به کسی نمی‌دهیم.</p>
    </section>
  );
}
