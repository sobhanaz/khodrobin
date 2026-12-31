import AdminConsole from '@/components/account/AdminConsole';

export const metadata = { title: 'مدیریت — نوربالا', robots: { index: false, follow: false } };

/* Linked only from an operator's own account page. The door is the accounts
   service's: it answers anyone else 404. */
export default function AdminPage() {
  return <AdminConsole />;
}
