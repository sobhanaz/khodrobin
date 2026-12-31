import { Suspense } from 'react';
import LoginForm from '@/components/account/LoginForm';

export const metadata = { title: 'ورود — نوربالا', robots: { index: false } };

export default function LoginPage() {
  return <Suspense><LoginForm /></Suspense>;
}
