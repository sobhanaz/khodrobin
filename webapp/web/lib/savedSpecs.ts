/* Cars a person follows, in their own browser: the spec and the median on the
 * day it was saved, so that /saved can say what has moved since. The same rules
 * as lib/saved.ts, which keeps single listings.
 *
 * The site was called KhodroBin until it became Nurbala; what somebody saved
 * then is under the old name, and is carried over the first time it is read. */
export interface SavedSpec { key: string; name: string; median: number | null; at: string }

const KEY = 'nurbala.specs.v1';
const OLD_KEY = 'khodrobin.saved.v1';
const EVENT = 'nurbala-specs';
const MAX = 60;
// The key goes into an API path, and storage is something a person can edit by hand.
const SHAPE = /^[a-z0-9-]+(?:\/[a-z0-9-]+){5}$/;

export function readSpecs(raw: string | null): SavedSpec[] {
  try {
    const got = JSON.parse(raw ?? '{}')?.specs;
    const seen = new Set<string>();
    return (Array.isArray(got) ? got : []).filter((s) => {
      const ok = s && typeof s.key === 'string' && SHAPE.test(s.key) && typeof s.name === 'string' && !seen.has(s.key);
      if (ok) seen.add(s.key);
      return ok;
    }).slice(0, MAX).map((s) => ({
      key: s.key, name: s.name, at: typeof s.at === 'string' ? s.at : '',
      median: typeof s.median === 'number' && s.median > 0 ? s.median : null,
    }));
  } catch {
    return [];
  }
}

export function savedSpecs(): SavedSpec[] {
  try {
    const store = window.localStorage;
    return readSpecs(store.getItem(KEY) ?? store.getItem(OLD_KEY));
  } catch {
    return [];
  }
}

/** Saves or removes a spec; returns whether it is saved now. */
export function toggleSpec(entry: Omit<SavedSpec, 'at'>): boolean {
  const list = savedSpecs();                    // read again: another tab may have saved since
  const had = list.some((s) => s.key === entry.key);
  const next = had ? list.filter((s) => s.key !== entry.key)
    : [{ ...entry, at: new Date().toISOString() }, ...list].slice(0, MAX);
  try {
    window.localStorage.setItem(KEY, JSON.stringify({ specs: next }));
    window.dispatchEvent(new Event(EVENT));
  } catch {
    return had;
  }
  return !had;
}

export function onSpecsChange(fn: () => void): () => void {
  window.addEventListener(EVENT, fn);
  window.addEventListener('storage', fn);
  return () => { window.removeEventListener(EVENT, fn); window.removeEventListener('storage', fn); };
}
