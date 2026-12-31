import type { MetadataRoute } from 'next';
import { siteUrl } from '@/lib/site';

export const dynamic = 'force-dynamic';

export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: '*', allow: '/', disallow: ['/api/', '/account', '/admin', '/operator', '/login', '/register', '/verify', '/reset', '/forgot', '/seller-login', '/my-listings'] },
    sitemap: `${siteUrl()}/sitemap.xml`,
  };
}
