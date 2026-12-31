import { faNum } from '@/lib/format';

export const MAX_MILLIONS = 100_000;

/** Whole millions as people say them: «۸۰۰ میلیون», «۱٫۲ میلیارد». */
export function sayMillions(m: number): string {
  return m >= 1000 && m % 100 === 0
    ? `${new Intl.NumberFormat('fa-IR').format(m / 1000)} میلیارد` : `${faNum(m)} میلیون`;
}
