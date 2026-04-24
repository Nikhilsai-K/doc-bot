import { Sparkles } from 'lucide-react';

const SAMPLE_QUESTIONS = [
  'What is this document asking me to do?',
  'What is the deadline?',
  'Explain section 3 like I am 5.',
];

export default function OnboardingTour({ onClose }: { onClose: () => void }) {
  return (
    <div className="animate-fade-in mx-4 mt-3 rounded-lg border border-brand-100 bg-brand-50 p-4 text-sm text-brand-900">
      <div className="mb-2 flex items-center gap-2 font-semibold">
        <Sparkles className="h-4 w-4" /> Welcome to LinguaDoc
      </div>
      <p className="mb-3">
        Open any PDF — even scanned Japanese tax forms — and ask questions in your language. Every answer
        includes citations.
      </p>
      <div className="mb-3 space-y-1">
        {SAMPLE_QUESTIONS.map((q) => (
          <div key={q} className="rounded-md bg-white/60 px-2 py-1 text-xs text-slate-700">
            “{q}”
          </div>
        ))}
      </div>
      <button
        className="rounded-md bg-brand-500 px-3 py-1.5 text-xs font-medium text-white hover:bg-brand-600"
        onClick={onClose}
      >
        Got it
      </button>
    </div>
  );
}
