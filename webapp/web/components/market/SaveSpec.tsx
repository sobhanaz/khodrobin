'use client';

import { useEffect, useState } from 'react';
import { type Spec, specTitle } from '@/lib/market';
import { onSpecsChange, savedSpecs, toggleSpec } from '@/lib/savedSpecs';

export default function SaveSpec({ spec }: { spec: Spec }) {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const sync = () => setOn(savedSpecs().some((s) => s.key === spec.key));
    sync();
    return onSpecsChange(sync);
  }, [spec.key]);
  return (
    <button type="button" className={on ? 'btn-solid' : 'btn'} aria-pressed={on}
            onClick={() => setOn(toggleSpec({ key: spec.key, name: specTitle(spec), median: spec.median_reliable ? spec.median_price : null }))}>
      {on ? 'دنبال می‌کنی' : 'قیمتش را دنبال کن'}
    </button>
  );
}
