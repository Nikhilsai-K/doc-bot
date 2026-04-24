import { Lock } from 'lucide-react';

interface Props {
  isSaved: boolean;
}

export default function PrivacyBanner({ isSaved }: Props) {
  return (
    <div className="flex items-center gap-2 border-b border-slate-100 bg-slate-50 px-4 py-1.5 text-xs text-slate-600">
      <Lock className="h-3.5 w-3.5" />
      {isSaved ? (
        <span>Saved to your library. Delete anytime from the dashboard.</span>
      ) : (
        <span>Not saved. This document is deleted automatically within 1 hour.</span>
      )}
    </div>
  );
}
