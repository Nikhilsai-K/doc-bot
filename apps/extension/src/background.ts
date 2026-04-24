/**
 * Background service worker (Manifest V3).
 *
 * Responsibilities:
 * - Track the most-recent PDF URL per tab using chrome.webRequest.onBeforeRequest.
 * - Handle toolbar icon clicks → ask the active tab's content script to open the sidebar.
 * - Relay chat SSE streaming from the backend to the sidebar so the HTTP
 *   connection survives sidebar reloads.
 */

import type { ExtensionMessage } from '@linguadoc/shared-types';

import { API_BASE_URL, AUTH_TOKEN_KEY } from './sidebar/lib/constants';

const recentPdfByTab = new Map<number, string>();

chrome.webRequest.onBeforeRequest.addListener(
  (details) => {
    if (details.tabId < 0) return;
    const url = details.url;
    const isPdf =
      url.toLowerCase().endsWith('.pdf') ||
      /\.pdf(\?|#|$)/i.test(url) ||
      (details.type === 'main_frame' && /content-type=application\/pdf/i.test(url));
    if (isPdf) {
      recentPdfByTab.set(details.tabId, url);
    }
  },
  { urls: ['<all_urls>'], types: ['main_frame', 'sub_frame', 'xmlhttprequest'] },
);

chrome.tabs.onRemoved.addListener((tabId) => {
  recentPdfByTab.delete(tabId);
});

chrome.action.onClicked.addListener(async (tab) => {
  if (!tab.id) return;
  const pdfUrl = recentPdfByTab.get(tab.id) ?? tab.url ?? '';
  try {
    await chrome.tabs.sendMessage(tab.id, {
      type: 'OPEN_SIDEBAR',
      pdfUrl,
    });
  } catch {
    // Content script may not be injected (chrome:// pages, etc.) — attempt explicit inject.
    try {
      await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        files: ['src/content.ts'],
      });
      await chrome.tabs.sendMessage(tab.id, { type: 'OPEN_SIDEBAR', pdfUrl });
    } catch (err) {
      console.warn('[LinguaDoc] Could not open sidebar on this page:', err);
    }
  }
});

// Chat streaming relay — the sidebar opens a port, we proxy the SSE bytes.
chrome.runtime.onConnect.addListener((port) => {
  if (port.name !== 'chat-stream') return;

  port.onMessage.addListener(async (msg: ExtensionMessage & { requestId?: string }) => {
    if (msg.type !== 'CHAT_SEND') return;
    const { documentId, message, userLanguage } = msg;
    const token = await getAuthToken();
    if (!token) {
      port.postMessage({ type: 'CHAT_ERROR', message: 'Not signed in.' });
      return;
    }
    try {
      const resp = await fetch(`${API_BASE_URL}/v1/chat/stream`, {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          authorization: `Bearer ${token}`,
          accept: 'text/event-stream',
        },
        body: JSON.stringify({
          document_id: documentId,
          message,
          user_language: userLanguage,
        }),
      });
      if (!resp.ok || !resp.body) {
        port.postMessage({
          type: 'CHAT_ERROR',
          message: `Backend error (${resp.status}). Please try again.`,
        });
        return;
      }
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';
      let currentEvent = '';
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const lines = buf.split('\n');
        buf = lines.pop() ?? '';
        for (const raw of lines) {
          const line = raw.trimEnd();
          if (line.startsWith('event:')) {
            currentEvent = line.slice(6).trim();
          } else if (line.startsWith('data:')) {
            const payload = line.slice(5).trim();
            if (!payload) continue;
            try {
              const data = JSON.parse(payload);
              if (currentEvent === 'token') {
                port.postMessage({ type: 'CHAT_TOKEN', delta: data.delta });
              } else if (currentEvent === 'citation') {
                port.postMessage({ type: 'CHAT_CITATION', citation: data.citation });
              } else if (currentEvent === 'done') {
                port.postMessage({ type: 'CHAT_DONE', messageId: data.message_id });
              } else if (currentEvent === 'error') {
                port.postMessage({ type: 'CHAT_ERROR', message: data.message });
              }
            } catch {
              // ignore malformed line
            }
          } else if (line === '') {
            currentEvent = '';
          }
        }
      }
    } catch (err) {
      port.postMessage({
        type: 'CHAT_ERROR',
        message: (err as Error).message ?? 'Network error.',
      });
    }
  });
});

async function getAuthToken(): Promise<string | null> {
  const stored = await chrome.storage.local.get(AUTH_TOKEN_KEY);
  return (stored[AUTH_TOKEN_KEY] as string) ?? null;
}
