import type { Citation, SupportedLanguage } from '@linguadoc/shared-types';

export interface ChatCallbacks {
  onToken: (delta: string) => void;
  onCitation: (c: Citation) => void;
  onDone: (messageId: string) => void;
  onError: (msg: string) => void;
}

export function startChatStream(
  params: { documentId: string; message: string; userLanguage: SupportedLanguage },
  callbacks: ChatCallbacks,
): () => void {
  const port = chrome.runtime.connect({ name: 'chat-stream' });
  port.onMessage.addListener((msg) => {
    switch (msg.type) {
      case 'CHAT_TOKEN':
        callbacks.onToken(msg.delta);
        break;
      case 'CHAT_CITATION':
        callbacks.onCitation(msg.citation);
        break;
      case 'CHAT_DONE':
        callbacks.onDone(msg.messageId);
        port.disconnect();
        break;
      case 'CHAT_ERROR':
        callbacks.onError(msg.message);
        port.disconnect();
        break;
    }
  });
  port.postMessage({
    type: 'CHAT_SEND',
    documentId: params.documentId,
    message: params.message,
    userLanguage: params.userLanguage,
  });
  return () => port.disconnect();
}
