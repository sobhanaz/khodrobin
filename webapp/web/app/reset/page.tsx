import { Suspense } from 'react';
import { ResetForm } from '@/components/account/ResetForms';

export const metadata = { title: 'رمز تازه — نوربالا', robots: { index: false } };

export default function ResetPage() {
  return <Suspense><ResetForm /></Suspense>;
}
