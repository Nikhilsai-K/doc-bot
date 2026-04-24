import { RTL_LANGUAGES, type SupportedLanguage } from '@linguadoc/shared-types';
import { useEffect, useState } from 'react';

import { getDocument, ingestDocument, ingestFile } from './lib/api';
import { AUTH_TOKEN_KEY, ONBOARDING_SEEN_KEY, USER_LANG_KEY } from './lib/constants';
import { extractPdf, fetchPdfBytes } from './lib/pdf';
import { useSidebar } from './lib/store';
import ChatPanel from './components/ChatPanel';
import Header from './components/Header';
import OnboardingTour from './components/OnboardingTour';
import PrivacyBanner from './components/PrivacyBanner';
import SignInRequired from './components/SignInRequired';

function useQueryParam(name: string): string | null {
  const [val] = useState<string | null>(() => new URLSearchParams(location.search).get(name));
  return val;
}

export default function App() {
  const pdfUrl = useQueryParam('pdf') ?? '';
  const {
    userLanguage,
    setUserLanguage,
    authToken,
    setAuthToken,
    document: doc,
    setDocument,
    ingesting,
    setIngesting,
    error,
    setError,
    resetMessages,
  } = useSidebar();
  const [showOnboarding, setShowOnboarding] = useState(false);

  // Load persisted user language + auth token.
  useEffect(() => {
    (async () => {
      const stored = await chrome.storage.local.get([USER_LANG_KEY, AUTH_TOKEN_KEY, ONBOARDING_SEEN_KEY]);
      if (stored[USER_LANG_KEY]) setUserLanguage(stored[USER_LANG_KEY] as SupportedLanguage);
      if (stored[AUTH_TOKEN_KEY]) setAuthToken(stored[AUTH_TOKEN_KEY] as string);
      if (!stored[ONBOARDING_SEEN_KEY]) setShowOnboarding(true);
    })();
  }, [setAuthToken, setUserLanguage]);

  // Persist language changes.
  useEffect(() => {
    void chrome.storage.local.set({ [USER_LANG_KEY]: userLanguage });
    document.documentElement.lang = userLanguage;
    document.documentElement.dir = RTL_LANGUAGES.includes(userLanguage) ? 'rtl' : 'ltr';
  }, [userLanguage]);

  // Auto-ingest PDF when we have auth and a URL.
  useEffect(() => {
    if (!authToken || !pdfUrl || doc || ingesting) return;
    void (async () => {
      setIngesting(true);
      setError(null);
      resetMessages();
      try {
        const buffer = await fetchPdfBytes(pdfUrl);
        const { pages, looksScanned } = await extractPdf(buffer);
        if (looksScanned) {
          const blob = new Blob([buffer], { type: 'application/pdf' });
          const file = new File([blob], 'scan.pdf', { type: 'application/pdf' });
          const { document_id } = await ingestFile(file, 'pdf');
          await pollUntilReady(document_id);
        } else {
          const { document_id } = await ingestDocument({
            source_type: 'pdf',
            source_url: pdfUrl,
            client_text_pages: pages.map((p) => ({ page: p.page, text: p.text })),
          });
          const meta = await getDocument(document_id);
          setDocument(meta);
        }
      } catch (err) {
        setError(
          (err as Error).message ?? 'We had trouble reading that document. Try again or upload a different file.',
        );
      } finally {
        setIngesting(false);
      }
    })();
  }, [authToken, pdfUrl, doc, ingesting, setIngesting, setDocument, setError, resetMessages]);

  async function pollUntilReady(documentId: string): Promise<void> {
    for (let i = 0; i < 40; i++) {
      const meta = await getDocument(documentId);
      if (meta.status === 'ready') {
        setDocument(meta);
        return;
      }
      if (meta.status === 'failed') {
        throw new Error('Document processing failed.');
      }
      await new Promise((r) => setTimeout(r, 1500));
    }
    throw new Error('Document took too long to process.');
  }

  function handleCloseOnboarding() {
    setShowOnboarding(false);
    void chrome.storage.local.set({ [ONBOARDING_SEEN_KEY]: '1' });
  }

  if (!authToken) {
    return (
      <div className="flex h-full flex-col">
        <Header />
        <SignInRequired />
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col bg-white">
      <Header />
      {showOnboarding && <OnboardingTour onClose={handleCloseOnboarding} />}
      <PrivacyBanner isSaved={doc?.is_saved ?? false} />
      {error && (
        <div className="mx-4 my-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          {error}
        </div>
      )}
      <ChatPanel ingesting={ingesting} doc={doc} />
    </div>
  );
}
