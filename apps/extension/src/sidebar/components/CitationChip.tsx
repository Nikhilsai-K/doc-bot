import { BookOpen } from 'lucide-react';
import { useState } from 'react';

interface Props {
  page: number;
  paragraph: number;
  quoted: string;
  onClick: () => void;
}

export default function CitationChip({ page, paragraph, quoted, onClick }: Props) {
  const [hover, setHover] = useState(false);
  return (
    <span className="relative">
      <button
        type="button"
        onClick={onClick}
        onMouseEnter={() => setHover(true)}
        onMouseLeave={() => setHover(false)}
        className="inline-flex items-center gap-1 rounded-full border border-brand-200 bg-brand-50 px-2 py-0.5 text-[11px] font-medium text-brand-700 hover:border-brand-400 hover:bg-brand-100"
      >
        <BookOpen className="h-3 w-3" />
        p.{page} ¶{paragraph}
      </button>
      {hover && quoted && (
        <div
          role="tooltip"
          className="absolute bottom-full left-0 z-20 mb-1 w-64 rounded-md border border-slate-200 bg-white p-2 text-[11px] leading-snug text-slate-800 shadow-lg"
        >
          “{quoted}”
        </div>
      )}
    </span>
  );
}
