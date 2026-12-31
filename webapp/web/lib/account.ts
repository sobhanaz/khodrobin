'use client';

/* The reader's account (services/auth): saved searches and price alerts, and for
 * the operator the admin console. Searching never needs one.
 *
 * The access token lives in this module's memory and nowhere else: one in
 * localStorage outlives the tab and is readable by any script on the page. The
 * refresh token is in an HttpOnly cookie the page cannot read, so a reload asks
 * for a new access token -- and asks only where the server's readable hint says
 * there is a session, because most visitors never have one. */
import { useEffect, useSyncExternalStore } from 'react';

export interface User { id: number; email: string; name: string | null; verified: boolean; admin: boolean }
interface State { user: User | null; ready: boolean }

const SERVER: State = { user: null, ready: false };
let token: string | null = null;
let state: State = SERVER;
let starting: Promise<void> | null = null;
const listeners = new Set<() => void>();

function set(next: State) {
  state = next;
  listeners.forEach((fn) => fn());
}

export class AccountError extends Error {
  constructor(readonly status: number, message: string) { super(message); }
}

async function send(path: string, method: string, body?: unknown): Promise<Response> {
  return fetch(`/api/auth${path}`, {
    method, credentials: 'include',
    headers: {
      ...(token ? { authorization: `Bearer ${token}` } : {}),
      ...(body === undefined ? {} : { 'content-type': 'application/json' }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

async function refresh(): Promise<boolean> {
  const r = await send('/refresh', 'POST').catch(() => null);
  token = r?.ok ? ((await r.json()).access_token ?? null) : null;
  return token !== null;
}

/** One request to the accounts service. An access token that ran out is renewed
 *  once and the request sent again. */
export async function account(path: string, method = 'GET', body?: unknown): Promise<Response> {
  let r: Response;
  try {
    r = await send(path, method, body);
    if (r.status === 401 && token && await refresh()) r = await send(path, method, body);
  } catch {
    throw new AccountError(0, 'ارتباط برقرار نشد. یک لحظه بعد دوباره امتحان کن.');
  }
  if (!r.ok) {
    const said = await r.json().catch(() => null);
    throw new AccountError(r.status, said?.error ?? 'انجام نشد. دوباره امتحان کن.');
  }
  return r;
}

export async function accountJson<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  return (await account(path, method, body)).json() as Promise<T>;
}

async function loadMe() {
  set({ user: await accountJson<User>('/me').catch(() => null), ready: true });
}

export async function login(email: string, password: string): Promise<void> {
  const r = await accountJson<{ access_token: string }>('/login', 'POST', { email, password });
  token = r.access_token;
  await loadMe();
}

export async function logout(): Promise<void> {
  await send('/logout', 'POST').catch(() => null);
  token = null;
  set({ user: null, ready: true });
}

function start(): Promise<void> {
  starting ??= (async () => {
    const hinted = document.cookie.split('; ').some((c) => c.startsWith('kb_session='));
    if (hinted && await refresh()) await loadMe();
    else set({ user: null, ready: true });
  })();
  return starting;
}

export function useAccount(): State {
  const s = useSyncExternalStore((fn) => { listeners.add(fn); return () => listeners.delete(fn); }, () => state, () => SERVER);
  useEffect(() => { void start(); }, []);
  return s;
}

export const emailOk = (v: string) => /^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$/.test(v.trim());

/* The policy the server enforces (services/auth, passwordProblem), said while it
   is typed. Counted in code points as the server counts runes. */
export function passwordRules(pw: string): { fa: string; ok: boolean }[] {
  return [
    { fa: 'دست‌کم ۱۰ نویسه', ok: [...pw].length >= 10 },
    { fa: 'دست‌کم یک نماد، مثل ! یا @ یا ؟', ok: /[^\p{L}\p{N}\s]/u.test(pw) },
    { fa: 'دست‌کم یک حرف بزرگ لاتین، مثل A', ok: /\p{Lu}/u.test(pw) },
  ];
}
