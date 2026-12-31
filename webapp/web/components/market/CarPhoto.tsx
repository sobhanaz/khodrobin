'use client';

import Image from 'next/image';
import { useState } from 'react';

/** A listing's photo, by way of this site's own image route (next.config.mjs), so
 *  that opening a page tells no marketplace who opened it. A photo goes when its ad
 *  does, so one that will not load is said to be missing, not left as a hole. */
export default function CarPhoto({ src, alt, className = '' }: { src: string | null; alt: string; className?: string }) {
  const [gone, setGone] = useState(false);
  return (
    <div className={`relative overflow-hidden rounded-xl bg-sunk aspect-[4/3] ${className}`}>
      {src?.startsWith('https://') && !gone
        ? <Image src={src} alt={alt} fill sizes="(max-width: 640px) 100vw, 260px" className="object-cover" onError={() => setGone(true)} />
        : <span className="absolute inset-0 grid place-items-center text-[12px] text-ink-3">بدون عکس</span>}
    </div>
  );
}
