import { BookOpen, Languages, Lock, ScanLine, Sparkles, Zap } from 'lucide-react';

const FEATURES = [
  {
    icon: Zap,
    title: 'Zero-friction',
    body: 'Works where you already are. No upload step, no leaving the tab.',
  },
  {
    icon: Languages,
    title: 'Answers in your language',
    body: 'Read Japanese docs, ask in English (or vice versa). 15 languages at launch.',
  },
  {
    icon: ScanLine,
    title: 'Built-in OCR',
    body: 'Scanned PDFs work just like text PDFs — Mistral OCR handles Japanese beautifully.',
  },
  {
    icon: BookOpen,
    title: 'Citations you can trust',
    body: 'Every claim links back to the exact paragraph. Click to scroll the PDF.',
  },
  {
    icon: Lock,
    title: 'Privacy-first',
    body: 'Documents are processed, not retained — unless you opt in to save.',
  },
  {
    icon: Sparkles,
    title: 'Natural chat',
    body: 'No translation dump. Focused answers to what you actually care about.',
  },
];

export default function Features() {
  return (
    <section className="border-t border-slate-100 bg-slate-50/60 py-16">
      <div className="mx-auto max-w-6xl px-6">
        <h2 className="text-center text-2xl font-semibold text-slate-900">
          Built for documents you can’t quite read.
        </h2>
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, body }) => (
            <div
              key={title}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-md bg-brand-50 text-brand-600">
                <Icon className="h-5 w-5" />
              </div>
              <div className="font-medium text-slate-900">{title}</div>
              <p className="mt-1 text-sm text-slate-600">{body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
