'use client';

import Link from 'next/link';
import { useAccount } from '@/lib/account';

/** The header's way in. «ورود» until the session is known, so nothing jumps for
 *  the many who never have one. */
export default function AccountLink() {
  const { user } = useAccount();
  return (
    <Link href={user ? '/account' : '/login'}
          className="shrink-0 whitespace-nowrap rounded-full border border-line px-3 py-1.5 text-[13px] text-ink-2 no-underline hover:border-accent hover:text-ink">
      {user ? 'حساب من' : 'ورود'}
    </Link>
  );
}
