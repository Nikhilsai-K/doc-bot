import { Check } from 'lucide-react';
import Link from 'next/link';

const TIERS = [
  {
    name: 'Free',
    price: '$0',
    per: 'forever',
    features: [
      '20 documents/day',
      'OCR up to 10 pages/doc',
      'Chat with citations',
      '15 languages',
    ],
    cta: { label: 'Get started', href: '/sign-up' },
    highlight: false,
  },
  {
    name: 'Pro',
    price: '$9',
    per: '/month',
    features: [
      'Unlimited documents',
      'Unlimited OCR pages',
      'Save to library',
      'Persistent chat history',
      'Priority processing',
    ],
    cta: { label: 'Upgrade to Pro', href: '/dashboard' },
    highlight: true,
  },
  {
    name: 'Teams',
    price: '$29',
    per: '/month',
    features: ['Everything in Pro', 'Shared libraries', 'Admin console', 'SSO (coming soon)'],
    cta: { label: 'Contact sales', href: 'mailto:hello@linguadoc.app' },
    highlight: false,
  },
];

export default function Pricing() {
  return (
    <section id="pricing" className="border-t border-slate-100 py-16">
      <div className="mx-auto max-w-6xl px-6">
        <h2 className="text-center text-2xl font-semibold text-slate-900">Simple pricing</h2>
        <p className="mt-1 text-center text-slate-600">No credit card required to start.</p>
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {TIERS.map((tier) => (
            <div
              key={tier.name}
              className={`rounded-xl border p-6 shadow-sm ${
                tier.highlight
                  ? 'border-brand-500 bg-white ring-1 ring-brand-500'
                  : 'border-slate-200 bg-white'
              }`}
            >
              <div className="text-sm font-semibold uppercase tracking-wide text-brand-600">
                {tier.name}
              </div>
              <div className="mt-2 flex items-baseline gap-1">
                <span className="text-3xl font-bold text-slate-900">{tier.price}</span>
                <span className="text-sm text-slate-600">{tier.per}</span>
              </div>
              <ul className="mt-4 space-y-2 text-sm text-slate-700">
                {tier.features.map((f) => (
                  <li key={f} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-4 w-4 text-brand-500" /> {f}
                  </li>
                ))}
              </ul>
              <Link
                href={tier.cta.href}
                className={`mt-6 block rounded-md px-4 py-2 text-center text-sm font-medium ${
                  tier.highlight
                    ? 'bg-brand-500 text-white hover:bg-brand-600'
                    : 'border border-slate-200 bg-white text-slate-800 hover:bg-slate-50'
                }`}
              >
                {tier.cta.label}
              </Link>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
