import type { Citation, DocumentMetadata, SupportedLanguage } from '@linguadoc/shared-types';
import { create } from 'zustand';

export interface SidebarChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations: Citation[];
  streaming?: boolean;
}

interface SidebarState {
  userLanguage: SupportedLanguage;
  setUserLanguage: (lang: SupportedLanguage) => void;

  authToken: string | null;
  setAuthToken: (token: string | null) => void;

  document: DocumentMetadata | null;
  setDocument: (doc: DocumentMetadata | null) => void;

  messages: SidebarChatMessage[];
  appendUser: (content: string) => string;
  startAssistant: (id: string) => void;
  appendAssistantDelta: (id: string, delta: string) => void;
  addCitation: (id: string, citation: Citation) => void;
  finishAssistant: (id: string) => void;
  resetMessages: () => void;

  ingesting: boolean;
  setIngesting: (v: boolean) => void;

  error: string | null;
  setError: (err: string | null) => void;
}

export const useSidebar = create<SidebarState>((set) => ({
  userLanguage: 'en',
  setUserLanguage: (lang) => set({ userLanguage: lang }),

  authToken: null,
  setAuthToken: (token) => set({ authToken: token }),

  document: null,
  setDocument: (doc) => set({ document: doc }),

  messages: [],
  appendUser: (content) => {
    const id = crypto.randomUUID();
    set((s) => ({
      messages: [...s.messages, { id, role: 'user', content, citations: [] }],
    }));
    return id;
  },
  startAssistant: (id) => {
    set((s) => ({
      messages: [...s.messages, { id, role: 'assistant', content: '', citations: [], streaming: true }],
    }));
  },
  appendAssistantDelta: (id, delta) => {
    set((s) => ({
      messages: s.messages.map((m) =>
        m.id === id ? { ...m, content: m.content + delta } : m,
      ),
    }));
  },
  addCitation: (id, citation) => {
    set((s) => ({
      messages: s.messages.map((m) =>
        m.id === id ? { ...m, citations: [...m.citations, citation] } : m,
      ),
    }));
  },
  finishAssistant: (id) => {
    set((s) => ({
      messages: s.messages.map((m) =>
        m.id === id ? { ...m, streaming: false } : m,
      ),
    }));
  },
  resetMessages: () => set({ messages: [] }),

  ingesting: false,
  setIngesting: (v) => set({ ingesting: v }),

  error: null,
  setError: (err) => set({ error: err }),
}));
