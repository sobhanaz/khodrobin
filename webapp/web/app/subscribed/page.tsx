import { Suspense } from 'react';
import TokenPage from '@/components/account/TokenPage';

export const metadata = { title: 'خبرنامه — نوربالا', robots: { index: false } };

export default function SubscribedPage() {
  return (
    <Suspense>
      <TokenPage title="عضویت در خبرنامه" path="/subscribe/confirm"
                 done="عضو شدی. لغوش هم یک کلیک است، از پای هر ایمیل."
                 failed="یا لینک هنگام باز شدن از ایمیل بریده شده، یا این نشانی از فهرست حذف شده است." />
    </Suspense>
  );
}
