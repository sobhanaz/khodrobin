/* The market index (services/api): one car, every offer for it, five sources.
 *
 * The evidence engine answers for one listing at a time. This answers for one
 * SPEC -- brand, model, trim, gearbox, year and a mileage band -- and puts every
 * offer for it, from every source, under one key. Both read the same crawl.
 *
 * A median is quoted only where the index calls it reliable: three offers or
 * more. Below that it is the mean of two asking prices nobody is asking. */
import { faNum, faPlain, trimLabel } from '@/lib/format';

export interface Flag { code: string; message: string }

export interface Offer {
  source: string; source_id: string; source_fa: string; title: string | null;
  price: number; mileage_km: number | null; city: string | null;
  url: string; image: string | null; seen_at: string;
  flags: Flag[] | null; vs_median_pct: number;
}

export interface Spec {
  key: string; image: string | null;
  brand: string; brand_fa: string; model: string; model_fa: string;
  trim: string | null; gearbox: string; gearbox_fa: string | null;
  year: number; km_bucket: number | null;
  offer_count: number; source_count: number;
  median_price: number; median_reliable: boolean; min_price: number; max_price: number;
  flag_count: number; offers: Offer[];
}

export interface MarketSearch { query: string; result: { total: number; specs: Spec[] } }

export interface MarketStats {
  built_at: string;
  stats: {
    listings_captured: number; duplicates_collapsed: number; indexed: number;
    specs: number; multi_source_specs: number; flagged_offers: number; sources: string[];
  };
}

export interface Lookup {
  spec: Spec; offer: Offer; cheapest_offer?: Offer; overpay_pct?: number; other_sources: number;
}

export const SOURCE_NAMES: Record<string, string> = {
  divar: 'دیوار', bama: 'باما', hamrah: 'همراه‌مکانیک', khodro45: 'خودرو۴۵', sheypoor: 'شیپور',
};

export class MarketError extends Error {
  constructor(readonly status: number, readonly code: string | null, readonly fa: string | null) {
    super(fa ?? `HTTP ${status}`);
  }
}

/* A page drawn on the server asks the service by its own address; a browser asks
   this origin, and the edge (or next.config's rewrite) takes it there. */
const BASE = typeof window === 'undefined' ? (process.env.NURBALA_SEARCH_URL ?? 'http://127.0.0.1:8080') : '';

export async function market<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${BASE}/api/v1${path}`, { cache: 'no-store', ...init });
  const body = await r.json().catch(() => null);
  if (!r.ok) throw new MarketError(r.status, body?.error ?? null, body?.message_fa ?? null);
  return body as T;
}

export const marketSearch = (params: Record<string, string | number>) =>
  market<MarketSearch>(`/search?${new URLSearchParams(Object.entries(params).map(([k, v]) => [k, `${v}`]))}`);

export const lookupListing = (url: string) =>
  market<Lookup>('/lookup', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ url }) });

export const specPath = (key: string) => `/car/${key}`;

export function specName(s: Spec): string {
  return [s.brand_fa, s.model_fa].filter(Boolean).join(' ');
}

/** The index's trim is a slug: «type-5» is «تیپ ۵», and the rest the site already names. */
function trimName(slug: string | null): string | null {
  const type = slug?.match(/^type-(\d)$/);
  return type ? `تیپ ${faPlain(Number(type[1]))}` : slug && trimLabel(slug);
}

export function specTitle(s: Spec): string {
  return [specName(s), trimName(s.trim), `مدل ${faPlain(s.year)}`, s.gearbox_fa].filter(Boolean).join(' ');
}

export function mileageBand(s: Spec): string | null {
  return s.km_bucket == null ? null
    : `${faNum(s.km_bucket * 25)} تا ${faNum((s.km_bucket + 1) * 25)} هزار کیلومتر`;
}

/** «۱۲٪ زیر میانه», from the offer's own figure; null where the median is not quoted. */
export function vsMedian(pct: number, reliable: boolean): string | null {
  if (!reliable) return null;
  const n = Math.round(Math.abs(pct));
  return n < 1 ? 'هم‌اندازه‌ی میانه' : `${faNum(n)}٪ ${pct < 0 ? 'زیر' : 'بالای'} میانه`;
}

/** The cheapest offer of each source that has one, in the order of SOURCE_NAMES. */
export function bestBySource(s: Spec): Offer[] {
  const best = new Map<string, Offer>();
  for (const o of s.offers) {
    const had = best.get(o.source);
    if (!had || o.price < had.price) best.set(o.source, o);
  }
  return Object.keys(SOURCE_NAMES).flatMap((k) => best.get(k) ?? []);
}
