import Link from 'next/link';

export default function Nav() {
  return (
    <nav className="sticky top-0 z-20 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
        <Link href="/" className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <span className="flex h-7 w-7 items-center justify-center rounded-md bg-brand-500 text-white">L</span>
          LinguaDoc
        </Link>
        <div className="flex items-center gap-4 text-sm">
          <Link href="/#pricing" className="text-slate-700 hover:text-slate-900">
            Pricing
          </Link>
          <Link href="/privacy" className="text-slate-700 hover:text-slate-900">
            Privacy
          </Link>
          <Link href="/dashboard" className="text-slate-700 hover:text-slate-900">
            Dashboard
          </Link>
          <Link
            href="/sign-up"
            className="rounded-md bg-brand-500 px-3 py-1.5 text-white hover:bg-brand-600"
          >
            Install free
          </Link>
        </div>
      </div>
    </nav>
  );
}
