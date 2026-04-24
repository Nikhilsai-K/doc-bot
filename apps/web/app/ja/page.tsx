import Link from 'next/link';

import Footer from '@/components/Footer';
import Nav from '@/components/Nav';

export const metadata = {
  title: 'LinguaDoc — あらゆる書類を、あなたの言葉で',
  description:
    '日本語のPDFや契約書を英語で理解。LinguaDoc はブラウザー拡張で、書類にそのまま質問できます。',
};

export default function JaLandingPage() {
  return (
    <>
      <Nav />
      <main>
        <section className="mx-auto max-w-6xl px-6 pt-16 pb-12 md:pt-24 md:pb-16">
          <p className="mb-3 text-xs font-semibold uppercase tracking-widest text-brand-700">
            Chromium 拡張機能 · 日本語 + 英語で利用可能
          </p>
          <h1 className="text-4xl font-bold leading-tight text-slate-900 md:text-5xl">
            あらゆる書類を、<br />
            <span className="text-brand-600">あなたの言葉</span>で読む。
          </h1>
          <p className="mt-4 max-w-2xl text-lg text-slate-600">
            日本語のPDF、税務書類、契約書、請求書をChromeで開いたまま質問するだけ。
            英語で「これは何をすべき書類?」と聞けば、出典つきで答えます。
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              href="/sign-up"
              className="rounded-md bg-brand-500 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-600"
            >
              無料で始める
            </Link>
            <Link
              href="/#pricing"
              className="rounded-md border border-slate-200 bg-white px-5 py-2.5 text-sm font-medium text-slate-800 hover:bg-slate-50"
            >
              料金を見る
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
