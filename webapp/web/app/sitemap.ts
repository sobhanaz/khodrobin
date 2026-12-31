import type { MetadataRoute } from 'next';
import { marketSearch, specPath } from '@/lib/market';
import { siteUrl } from '@/lib/site';

export const dynamic = 'force-dynamic';

const PAGES = ['', '/search', '/filter', '/models', '/budget/800', '/before-buying', '/how-it-works', '/about', '/faq', '/contact'];

/* From the index as it stands: it changes with every crawl. Where it cannot be
   read, the site's own pages are still listed -- a sitemap that fails teaches a
   crawler to stop asking. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const base = siteUrl();
  const got = await marketSearch({ q: '', limit: 100 }).catch(() => null);
  return [
    ...PAGES.map((p) => ({ url: base + p, changeFrequency: 'weekly' as const, priority: p === '' ? 1 : 0.6 })),
    ...(got?.result.specs ?? []).map((s) => ({ url: base + specPath(s.key), changeFrequency: 'daily' as const, priority: s.source_count > 1 ? 0.8 : 0.4 })),
  ];
}
