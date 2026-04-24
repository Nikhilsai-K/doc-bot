import Link from 'next/link';

export default function Hero() {
  return (
    <section className="mx-auto max-w-6xl px-6 pt-16 pb-12 md:pt-24 md:pb-16">
      <div className="grid items-center gap-10 md:grid-cols-2">
        <div>
          <p className="mb-3 text-xs font-semibold uppercase tracking-widest text-brand-700">
            Chromium extension · Japanese + English at launch
          </p>
          <h1 className="text-4xl font-bold leading-tight text-slate-900 md:text-5xl">
            Chat with any document,<br /> in <span className="text-brand-600">your</span> language.
          </h1>
          <p className="mt-4 max-w-lg text-lg text-slate-600">
            Open a Japanese tax form in Chrome. Ask, “What is this asking me to do?” in English.
            LinguaDoc answers with citations, scrolls to the source, and keeps your document private.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              href="/sign-up"
              className="rounded-md bg-brand-500 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-600"
            >
              Get it for Chrome
            </Link>
            <Link
              href="/#pricing"
              className="rounded-md border border-slate-200 bg-white px-5 py-2.5 text-sm font-medium text-slate-800 hover:bg-slate-50"
            >
              See pricing
            </Link>
          </div>
          <p className="mt-3 text-xs text-slate-500">
            Works on Chrome, Edge, and Brave. Free for 20 docs/day.
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-gradient-to-br from-slate-50 to-white p-6 shadow-sm">
          <div className="rounded-lg border border-slate-200 bg-white shadow-sm">
            <div className="flex items-center gap-2 border-b border-slate-100 px-3 py-2 text-xs text-slate-500">
              <span className="h-2 w-2 rounded-full bg-red-400" />
              <span className="h-2 w-2 rounded-full bg-amber-400" />
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              <span className="ml-2 font-mono">令和五年分 確定申告書B.pdf</span>
            </div>
            <div className="space-y-3 p-4 text-sm">
              <div className="rounded-md bg-brand-500 px-3 py-2 text-white">
                What is this document asking me to do?
              </div>
              <div className="rounded-md border border-slate-200 bg-white px-3 py-2 text-slate-900">
                This is the Japanese final tax return (確定申告書B). It asks you to report your 2023
                income and calculate income tax owed. Submit by March 15, 2024.
                <div className="mt-2 flex gap-1.5">
                  <span className="rounded-full border border-brand-200 bg-brand-50 px-2 py-0.5 text-[11px] text-brand-700">
                    p.1 ¶2
                  </span>
                  <span className="rounded-full border border-brand-200 bg-brand-50 px-2 py-0.5 text-[11px] text-brand-700">
                    p.3 ¶5
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
