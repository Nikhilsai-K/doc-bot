import { useCallback } from 'react';

import { cn } from '../lib/cn';
import type { SidebarChatMessage } from '../lib/store';
import CitationChip from './CitationChip';

interface Props {
  message: SidebarChatMessage;
}

export default function ChatBubble({ message }: Props) {
  const isUser = message.role === 'user';

  const onCitationClick = useCallback((page: number) => {
    window.parent.postMessage({ type: 'SIDEBAR_SCROLL_TO_CITATION', page }, '*');
  }, []);

  return (
    <div
      className={cn(
        'flex animate-fade-in',
        isUser ? 'justify-end' : 'justify-start',
      )}
    >
      <div
        className={cn(
          'max-w-[92%] whitespace-pre-wrap rounded-lg px-3 py-2 text-sm leading-relaxed',
          isUser
            ? 'bg-brand-500 text-white'
            : 'border border-slate-200 bg-white text-slate-900',
        )}
      >
        {message.content || (!isUser && message.streaming && <TypingDots />)}
        {!isUser && message.streaming && message.content && <Caret />}
        {!isUser && message.citations.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {message.citations.map((c, i) => (
              <CitationChip
                key={`${c.chunk_id}-${i}`}
                page={c.page}
                paragraph={c.paragraph}
                quoted={c.quoted_text}
                onClick={() => onCitationClick(c.page)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function TypingDots() {
  return (
    <span className="inline-flex gap-0.5 align-middle">
      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-slate-400" />
      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-slate-400" style={{ animationDelay: '150ms' }} />
      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-slate-400" style={{ animationDelay: '300ms' }} />
    </span>
  );
}

function Caret() {
  return <span className="ml-0.5 inline-block h-4 w-0.5 animate-blink bg-slate-400 align-middle" />;
}
