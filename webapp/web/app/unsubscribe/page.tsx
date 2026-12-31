import { Suspense } from 'react';
import TokenPage from '@/components/account/TokenPage';

export const metadata = { title: 'لغو اشتراک — نوربالا', robots: { index: false } };

export default function UnsubscribePage() {
  return (
    <Suspense>
      <TokenPage title="لغو اشتراک" path="/unsubscribe"
                 done="لغو شد؛ دیگر خبرنامه‌ای نمی‌آید. هشدارهای قیمتی که خودت ساخته‌ای سر جایشان هستند."
                 failed="لینک را کامل از ایمیل باز کن. اگر باز هم ایمیل می‌آید، از صفحه‌ی تماس بگو تا دستی حذفت کنیم." />
    </Suspense>
  );
}
