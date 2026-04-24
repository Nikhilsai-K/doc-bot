import { LogIn } from 'lucide-react';

import { API_BASE_URL, AUTH_TOKEN_KEY } from '../lib/constants';

export default function SignInRequired() {
  async function openSignIn() {
    const url = API_BASE_URL.replace(/\/$/, '').replace(/api\./, '').replace(/^https?:\/\//, '');
    const webUrl = `https://${url || 'linguadoc.app'}/sign-in?extension=1`;
    chrome.tabs.create({ url: webUrl });
  }
  async function pasteToken() {
    const token = prompt('Paste your session token (from linguadoc.app/extension):');
    if (!token) return;
    await chrome.storage.local.set({ [AUTH_TOKEN_KEY]: token });
    location.reload();
  }
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-4 p-8 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-brand-50 text-brand-600">
        <LogIn className="h-6 w-6" />
      </div>
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Sign in to LinguaDoc</h2>
        <p className="mt-1 text-sm text-slate-600">
          A free account gives you 20 documents per day. Your documents are not saved unless you turn on
          “Save to library”.
        </p>
      </div>
      <div className="flex flex-col gap-2">
        <button
          className="rounded-md bg-brand-500 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600"
          onClick={openSignIn}
        >
          Open sign-in page
        </button>
        <button
          className="rounded-md border border-slate-200 bg-white px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
          onClick={pasteToken}
        >
          Paste session token
        </button>
      </div>
    </div>
  );
}
