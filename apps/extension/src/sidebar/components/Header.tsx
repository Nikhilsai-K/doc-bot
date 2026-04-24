import { LANGUAGE_LABELS, SUPPORTED_LANGUAGES, type SupportedLanguage } from '@linguadoc/shared-types';
import { Languages, X } from 'lucide-react';

import { useSidebar } from '../lib/store';

export default function Header() {
  const { userLanguage, setUserLanguage, document: doc } = useSidebar();

  return (
    <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3">
      <div className="flex items-center gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-500 text-white">
          <span className="text-sm font-semibold">L</span>
        </div>
        <div>
          <div className="text-sm font-semibold text-slate-900">LinguaDoc</div>
          {doc?.source_language && (
            <div className="text-xs text-slate-500">
              Document: {LANGUAGE_LABELS[doc.source_language as SupportedLanguage]?.en ?? doc.source_language}
              {doc.is_scanned ? ' · OCR' : ''}
            </div>
          )}
        </div>
      </div>
      <div className="flex items-center gap-2">
        <label className="flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700">
          <Languages className="h-3.5 w-3.5" />
          <select
            value={userLanguage}
            onChange={(e) => setUserLanguage(e.target.value as SupportedLanguage)}
            className="bg-transparent outline-none"
            aria-label="Chat language"
          >
            {SUPPORTED_LANGUAGES.map((lang) => (
              <option key={lang} value={lang}>
                {LANGUAGE_LABELS[lang].native}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100"
          aria-label="Close sidebar"
          onClick={() => window.parent.postMessage({ type: 'SIDEBAR_CLOSE' }, '*')}
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    </header>
  );
}
