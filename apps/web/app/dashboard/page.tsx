'use client';

import { useUser } from '@clerk/nextjs';
import { useQuery } from '@tanstack/react-query';
import { Library, Settings, TrendingUp } from 'lucide-react';

import Footer from '@/components/Footer';
import Nav from '@/components/Nav';
import { apiGet, apiPost } from '@/lib/api';

interface UsageSnapshot {
  date: string;
  plan: string;
  documents_processed: number;
  documents_limit: number;
  ocr_pages: number;
  ocr_pages_limit: number;
  llm_tokens_in: number;
  llm_tokens_out: number;
}

interface DocMeta {
  id: string;
  title: string | null;
  source_language: string | null;
  created_at: string;
  is_saved: boolean;
}

export default function DashboardPage() {
  const { user, isLoaded } = useUser();

  const usageQ = useQuery<UsageSnapshot>({
    queryKey: ['usage'],
    queryFn: () => apiGet<UsageSnapshot>('/v1/usage/current'),
    enabled: isLoaded && !!user,
  });

  const docsQ = useQuery<DocMeta[]>({
    queryKey: ['saved-docs'],
    queryFn: () => apiGet<DocMeta[]>('/v1/documents?saved_only=true'),
    enabled: isLoaded && !!user,
  });

  async function upgrade(plan: 'pro' | 'teams') {
    const { url } = await apiPost<{ url: string }>('/v1/billing/checkout', { plan });
    window.location.href = url;
  }

  async function openPortal() {
    const { url } = await apiPost<{ url: string }>('/v1/billing/portal', {});
    window.location.href = url;
  }

  if (!isLoaded) {
    return (
      <>
        <Nav />
        <main className="mx-auto max-w-5xl px-6 py-10">Loading…</main>
        <Footer />
      </>
    );
  }
  if (!user) {
    return (
      <>
        <Nav />
        <main className="mx-auto max-w-5xl px-6 py-10">
          <p>
            Please <a className="text-brand-600 underline" href="/sign-in">sign in</a> to view your
            dashboard.
          </p>
        </main>
        <Footer />
      </>
    );
  }

  const usage = usageQ.data;
  const docs = docsQ.data ?? [];

  return (
    <>
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-10">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold text-slate-900">Dashboard</h1>
          <p className="mt-1 text-sm text-slate-600">
            Welcome back, {user.firstName ?? user.primaryEmailAddress?.emailAddress}.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <Card icon={<TrendingUp className="h-4 w-4" />} title="Today's documents">
            <div className="text-2xl font-semibold text-slate-900">
              {usage?.documents_processed ?? 0}
              <span className="ml-1 text-sm font-normal text-slate-500">
                / {usage?.documents_limit ?? '—'}
              </span>
            </div>
            <p className="text-xs text-slate-500">Resets at midnight UTC.</p>
          </Card>
          <Card icon={<Library className="h-4 w-4" />} title="Saved library">
            <div className="text-2xl font-semibold text-slate-900">{docs.length}</div>
            <p className="text-xs text-slate-500">
              {usage?.plan === 'free'
                ? 'Upgrade to Pro to save documents.'
                : 'Your saved documents.'}
            </p>
          </Card>
          <Card icon={<Settings className="h-4 w-4" />} title="Plan">
            <div className="text-2xl font-semibold capitalize text-slate-900">{usage?.plan ?? '—'}</div>
            <div className="mt-2 flex flex-wrap gap-2">
              {usage?.plan === 'free' ? (
                <>
                  <button
                    className="rounded-md bg-brand-500 px-3 py-1 text-xs font-medium text-white hover:bg-brand-600"
                    onClick={() => upgrade('pro')}
                  >
                    Upgrade to Pro
                  </button>
                  <button
                    className="rounded-md border border-slate-200 px-3 py-1 text-xs text-slate-700 hover:bg-slate-50"
                    onClick={() => upgrade('teams')}
                  >
                    Teams
                  </button>
                </>
              ) : (
                <button
                  className="rounded-md border border-slate-200 px-3 py-1 text-xs text-slate-700 hover:bg-slate-50"
                  onClick={openPortal}
                >
                  Manage subscription
                </button>
              )}
            </div>
          </Card>
        </div>

        <section className="mt-10">
          <h2 className="text-lg font-semibold text-slate-900">Saved documents</h2>
          {docs.length === 0 ? (
            <p className="mt-2 text-sm text-slate-500">
              No saved documents yet. Turn on <em>Save to library</em> in the extension sidebar to keep
              documents here.
            </p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100 rounded-lg border border-slate-200 bg-white">
              {docs.map((d) => (
                <li key={d.id} className="flex items-center justify-between px-4 py-3">
                  <div>
                    <div className="font-medium text-slate-900">{d.title ?? 'Untitled'}</div>
                    <div className="text-xs text-slate-500">
                      {d.source_language ?? 'unknown'} ·{' '}
                      {new Date(d.created_at).toLocaleDateString()}
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>
      <Footer />
    </>
  );
}

function Card({
  icon,
  title,
  children,
}: {
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center gap-2 text-sm font-medium text-slate-700">
        {icon}
        {title}
      </div>
      <div className="mt-3">{children}</div>
    </div>
  );
}
