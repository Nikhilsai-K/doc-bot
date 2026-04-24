// Shared types between the extension, web dashboard, and (mirrored as Pydantic models) the API.
// Keep this file framework-agnostic: no React, no Next.js, no Node-specific imports.

export type SupportedLanguage =
  | 'en'
  | 'ja'
  | 'ko'
  | 'zh'
  | 'es'
  | 'fr'
  | 'de'
  | 'hi'
  | 'ar'
  | 'pt'
  | 'it'
  | 'ru'
  | 'vi'
  | 'th'
  | 'id';

export const SUPPORTED_LANGUAGES: SupportedLanguage[] = [
  'en',
  'ja',
  'ko',
  'zh',
  'es',
  'fr',
  'de',
  'hi',
  'ar',
  'pt',
  'it',
  'ru',
  'vi',
  'th',
  'id',
];

export const LANGUAGE_LABELS: Record<SupportedLanguage, { en: string; native: string }> = {
  en: { en: 'English', native: 'English' },
  ja: { en: 'Japanese', native: '日本語' },
  ko: { en: 'Korean', native: '한국어' },
  zh: { en: 'Chinese', native: '中文' },
  es: { en: 'Spanish', native: 'Español' },
  fr: { en: 'French', native: 'Français' },
  de: { en: 'German', native: 'Deutsch' },
  hi: { en: 'Hindi', native: 'हिन्दी' },
  ar: { en: 'Arabic', native: 'العربية' },
  pt: { en: 'Portuguese', native: 'Português' },
  it: { en: 'Italian', native: 'Italiano' },
  ru: { en: 'Russian', native: 'Русский' },
  vi: { en: 'Vietnamese', native: 'Tiếng Việt' },
  th: { en: 'Thai', native: 'ไทย' },
  id: { en: 'Indonesian', native: 'Bahasa Indonesia' },
};

export const RTL_LANGUAGES: SupportedLanguage[] = ['ar'];

export type DocumentSourceType = 'pdf' | 'docx' | 'google_doc' | 'gmail_attachment' | 'webpage';
export type DocumentStatus = 'pending' | 'processing' | 'ready' | 'failed';
export type Plan = 'free' | 'pro' | 'teams';

export interface DocumentIngestRequest {
  source_type: DocumentSourceType;
  source_url?: string;
  title?: string;
  // Client-extracted text: [page, text] pairs. Omitted when we must do OCR server-side.
  client_text_pages?: { page: number; text: string }[];
  detected_language?: SupportedLanguage;
  save_to_library?: boolean;
}

export interface DocumentMetadata {
  id: string;
  title: string | null;
  source_type: DocumentSourceType;
  source_url: string | null;
  source_language: SupportedLanguage | null;
  page_count: number | null;
  char_count: number | null;
  is_scanned: boolean;
  is_saved: boolean;
  status: DocumentStatus;
  purge_after: string | null;
  created_at: string;
  last_accessed_at: string | null;
}

export interface Citation {
  chunk_id: string;
  page: number;
  paragraph: number;
  quoted_text: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  response_language: SupportedLanguage | null;
  citations: Citation[];
  created_at: string;
}

export interface ChatStreamRequest {
  document_id: string;
  session_id?: string;
  message: string;
  user_language: SupportedLanguage;
}

// Server-sent event payloads
export type SSEEvent =
  | { type: 'session'; session_id: string }
  | { type: 'token'; delta: string }
  | { type: 'citation'; citation: Citation }
  | { type: 'done'; message_id: string; tokens_in: number; tokens_out: number }
  | { type: 'error'; code: string; message: string };

export interface UsageSnapshot {
  date: string;
  plan: Plan;
  documents_processed: number;
  documents_limit: number;
  ocr_pages: number;
  ocr_pages_limit: number;
  llm_tokens_in: number;
  llm_tokens_out: number;
}

// Extension <-> Service worker <-> Sidebar messaging
export type ExtensionMessage =
  | { type: 'OPEN_SIDEBAR' }
  | { type: 'CLOSE_SIDEBAR' }
  | { type: 'PDF_DETECTED'; url: string; tabId: number }
  | { type: 'REQUEST_PDF_BYTES'; url: string }
  | { type: 'PDF_BYTES_READY'; url: string; size: number }
  | { type: 'INGEST_TEXT'; pages: { page: number; text: string }[]; sourceUrl: string; title: string }
  | { type: 'INGEST_RESULT'; documentId: string; status: DocumentStatus }
  | { type: 'CHAT_SEND'; documentId: string; message: string; userLanguage: SupportedLanguage }
  | { type: 'CHAT_TOKEN'; delta: string }
  | { type: 'CHAT_CITATION'; citation: Citation }
  | { type: 'CHAT_DONE'; messageId: string }
  | { type: 'CHAT_ERROR'; message: string }
  | { type: 'SCROLL_TO_CITATION'; page: number; paragraph: number }
  | { type: 'AUTH_TOKEN_REQUEST' }
  | { type: 'AUTH_TOKEN_RESPONSE'; token: string | null };
