import Link from 'next/link';

import Footer from '@/components/Footer';
import Hero from '@/components/Hero';
import Features from '@/components/Features';
import Pricing from '@/components/Pricing';
import Nav from '@/components/Nav';

export default function HomePage() {
  return (
    <>
      <Nav />
      <main>
        <Hero />
        <Features />
        <Pricing />
        <section className="mx-auto max-w-4xl px-6 py-20 text-center">
          <h2 className="text-2xl font-semibold text-slate-900">Ready to understand any document?</h2>
          <p className="mt-2 text-slate-600">
            LinguaDoc is free for 20 documents/day. No credit card required.
          </p>
          <Link
            href="/sign-up"
            className="mt-6 inline-flex items-center justify-center rounded-md bg-brand-500 px-6 py-3 text-sm font-medium text-white hover:bg-brand-600"
          >
            Get started
          </Link>
        </section>
      </main>
      <Footer />
    </>
  );
}
