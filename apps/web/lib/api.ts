'use client';

import { useAuth } from '@clerk/nextjs';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'https://api.linguadoc.app';

async function authHeaders(): Promise<HeadersInit> {
  if (typeof window === 'undefined') return {};
  // Clerk client-side token
  const w = window as unknown as { Clerk?: { session?: { getToken: () => Promise<string> } } };
  const token = await w.Clerk?.session?.getToken();
  return token ? { authorization: `Bearer ${token}` } : {};
}

async function handle<T>(resp: Response): Promise<T> {
  if (!resp.ok) {
    let msg = resp.statusText;
    try {
      const body = await resp.json();
      msg = body.message ?? body.detail?.message ?? msg;
    } catch {
      // noop
    }
    throw new Error(msg);
  }
  return (await resp.json()) as T;
}

export async function apiGet<T>(path: string): Promise<T> {
  const resp = await fetch(`${API_BASE}${path}`, {
    headers: { ...(await authHeaders()) },
    credentials: 'omit',
  });
  return handle<T>(resp);
}

export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const resp = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', ...(await authHeaders()) },
    body: JSON.stringify(body),
    credentials: 'omit',
  });
  return handle<T>(resp);
}

export function useAuthReady(): boolean {
  const { isLoaded } = useAuth();
  return isLoaded;
}
