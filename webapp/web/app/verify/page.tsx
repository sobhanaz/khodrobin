import { Suspense } from 'react';
import { More } from '@/components/account/Form';
import { CodeForm } from '@/components/account/ResetForms';
import TokenPage from '@/components/account/TokenPage';

export const metadata = { title: 'تأیید ایمیل — نوربالا', robots: { index: false } };

export default function VerifyPage() {
  return (
    <Suspense>
      <TokenPage title="تأیید ایمیل" path="/verify" noToken={<CodeForm />}
                 done={<>ایمیلت تأیید شد. <More href="/login">وارد شو</More> و هشدار قیمت بساز.</>}
                 failed={<>لینک تازه را از <More href="/register">صفحه‌ی ساخت حساب</More> بگیر.</>} />
    </Suspense>
  );
}
