'use client';

import { useState } from 'react';
import { Field, Note } from '@/components/account/Form';
import { accountJson, emailOk } from '@/lib/account';

/* A message is kept in the accounts service's database before anything is mailed,
   so one is not lost on the day the mail is down. The same bounds as the server's,
   said beside the field; the server is the one that counts. */
const EMPTY = { name: '', email: '', subject: '', body: '' };

export default function ContactForm() {
  const [f, setF] = useState(EMPTY);
  const [state, setState] = useState<'' | 'busy' | 'sent'>('');
  const [said, setSaid] = useState('');
  const set = (k: keyof typeof EMPTY) => (v: string) => setF((had) => ({ ...had, [k]: v }));
  const length = [...f.body.trim()].length;
  if (state === 'sent') {
    return <Note tone="good">پیامت رسید و نگه داشته شد. اگر جواب بخواهد، به همان ایمیل می‌نویسیم.</Note>;
  }
  return (
    <form className="panel flex flex-col gap-4 max-w-[640px]" onSubmit={async (e) => {
      e.preventDefault();
      setState('busy'); setSaid('');
      await accountJson('/contact', 'POST', { name: f.name.trim(), email: f.email.trim(), subject: f.subject.trim(), body: f.body.trim() })
        .then(() => setState('sent'), (x: Error) => { setSaid(x.message); setState(''); });
    }}>
      <Field id="c-name" label="نام" autoComplete="name" value={f.name} onChange={set('name')} />
      <Field id="c-email" label="ایمیل" type="email" ltr autoComplete="email" value={f.email} onChange={set('email')} hint="فقط برای جواب دادن به همین پیام." />
      <Field id="c-subject" label="موضوع (اختیاری)" value={f.subject} onChange={set('subject')} />
      <div>
        <label htmlFor="c-body" className="block mb-1.5 text-[13px] text-ink-2">پیام</label>
        <textarea id="c-body" rows={7} value={f.body} onChange={(e) => set('body')(e.target.value)}
                  className="w-full bg-ground border border-line rounded-2xl px-4 py-3 text-[15px] leading-8 text-ink focus:border-accent" />
        {length > 5000 && <p className="m-0 mt-1.5 text-[12.5px] text-bad">پیام از ۵۰۰۰ نویسه بیشتر شده.</p>}
      </div>
      {said && <Note tone="bad">{said}</Note>}
      <button type="submit" className="btn-solid min-h-[48px] self-start px-8"
              disabled={state === 'busy' || !f.name.trim() || !emailOk(f.email) || length < 10 || length > 5000}>
        {state === 'busy' ? 'در حال فرستادن…' : 'بفرست'}
      </button>
    </form>
  );
}
