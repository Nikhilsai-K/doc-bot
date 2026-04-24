import Link from 'next/link';

export default function Footer() {
  return (
    <footer className="border-t border-slate-100 bg-white py-10">
      <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-6 text-sm text-slate-600 md:flex-row md:items-center">
        <div>© {new Date().getFullYear()} LinguaDoc Labs, Inc.</div>
        <div className="flex flex-wrap gap-4">
          <Link href="/privacy" className="hover:text-slate-900">
            Privacy
          </Link>
          <Link href="/terms" className="hover:text-slate-900">
            Terms
          </Link>
          <a href="mailto:hello@linguadoc.app" className="hover:text-slate-900">
            Support
          </a>
          <Link href="/ja" className="hover:text-slate-900">
            日本語
          </Link>
        </div>
      </div>
    </footer>
  );
}
