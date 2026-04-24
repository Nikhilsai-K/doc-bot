import type { DocumentMetadata } from '@linguadoc/shared-types';
import { Send, Loader2 } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import { startChatStream } from '../lib/chat';
import { useSidebar } from '../lib/store';
import ChatBubble from './ChatBubble';

interface Props {
  ingesting: boolean;
  doc: DocumentMetadata | null;
}

export default function ChatPanel({ ingesting, doc }: Props) {
  const {
    messages,
    appendUser,
    startAssistant,
    appendAssistantDelta,
    addCitation,
    finishAssistant,
    userLanguage,
    setError,
  } = useSidebar();
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages]);

  const disabled = busy || ingesting || !doc || doc.status !== 'ready';

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!doc || !input.trim()) return;
    const userText = input.trim();
    setInput('');
    appendUser(userText);
    const assistantId = crypto.randomUUID();
    startAssistant(assistantId);
    setBusy(true);
    startChatStream(
      { documentId: doc.id, message: userText, userLanguage },
      {
        onToken: (delta) => appendAssistantDelta(assistantId, delta),
        onCitation: (c) => addCitation(assistantId, c),
        onDone: () => {
          finishAssistant(assistantId);
          setBusy(false);
        },
        onError: (msg) => {
          finishAssistant(assistantId);
          setError(msg);
          setBusy(false);
        },
      },
    );
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div
        ref={scrollRef}
        className="linguadoc-scrollbar flex-1 space-y-3 overflow-y-auto p-4"
      >
        {ingesting && (
          <div className="flex items-center gap-2 rounded-md bg-slate-50 px-3 py-2 text-sm text-slate-600">
            <Loader2 className="h-4 w-4 animate-spin" />
            Reading the document…
          </div>
        )}
        {!ingesting && !doc && (
          <div className="rounded-md border border-dashed border-slate-200 p-4 text-sm text-slate-500">
            Open a PDF in this tab and click the LinguaDoc icon to get started.
          </div>
        )}
        {messages.map((m) => (
          <ChatBubble key={m.id} message={m} />
        ))}
      </div>
      <form
        onSubmit={onSubmit}
        className="border-t border-slate-200 bg-white p-3"
      >
        <div className="flex items-end gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                void onSubmit(e as unknown as React.FormEvent);
              }
            }}
            placeholder={doc ? 'Ask a question about this document…' : 'Waiting for document…'}
            rows={2}
            disabled={disabled}
            className="linguadoc-scrollbar flex-1 resize-none rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 disabled:bg-slate-50"
          />
          <button
            type="submit"
            disabled={disabled || !input.trim()}
            className="flex h-10 w-10 items-center justify-center rounded-md bg-brand-500 text-white transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-50"
            aria-label="Send"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </form>
    </div>
  );
}
