import SavedSpecs from '@/components/market/SavedSpecs';
import SavedList from '@/components/SavedList';

export const metadata = { title: 'نشان‌شده‌ها — نوربالا' };

export default function SavedPage() {
  return <div className="flex flex-col gap-10"><SavedList /><SavedSpecs /></div>;
}
