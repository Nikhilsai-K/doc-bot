import type { DocumentIngestRequest, DocumentMetadata, UsageSnapshot } from '@linguadoc/shared-types';

import { API_BASE_URL, AUTH_TOKEN_KEY } from './constants';

async function getToken(): Promise<string | null> {
  const store = await chrome.storage.local.get(AUTH_TOKEN_KEY);
  return (store[AUTH_TOKEN_KEY] as string) ?? null;
}

async function authHeaders(): Promise<HeadersInit> {
  const token = await getToken();
  return token ? { authorization: `Bearer ${token}` } : {};
}

async function handle<T>(resp: Response): Promise<T> {
  if (!resp.ok) {
    let detail = '';
    try {
      const data = await resp.json();
      detail = data.message ?? data.detail?.message ?? JSON.stringify(data);
    } catch {
      detail = resp.statusText;
    }
    throw new Error(detail || `Request failed (${resp.status})`);
  }
  return (await resp.json()) as T;
}

export async function ingestDocument(body: DocumentIngestRequest): Promise<{ document_id: string; status: string }> {
  const resp = await fetch(`${API_BASE_URL}/v1/documents/ingest`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', ...(await authHeaders()) },
    body: JSON.stringify(body),
  });
  return handle<{ document_id: string; status: string }>(resp);
}

export async function ingestFile(
  file: File,
  sourceType: 'pdf' | 'docx',
  opts: { detectedLanguage?: string; saveToLibrary?: boolean } = {},
): Promise<{ document_id: string; status: string }> {
  const form = new FormData();
  form.set('file', file);
  form.set('source_type', sourceType);
  if (opts.detectedLanguage) form.set('detected_language', opts.detectedLanguage);
  form.set('save_to_library', String(!!opts.saveToLibrary));

  const resp = await fetch(`${API_BASE_URL}/v1/documents/ingest-file`, {
    method: 'POST',
    headers: await authHeaders(),
    body: form,
  });
  return handle(resp);
}

export async function getDocument(documentId: string): Promise<DocumentMetadata> {
  const resp = await fetch(`${API_BASE_URL}/v1/documents/${documentId}`, {
    headers: await authHeaders(),
  });
  return handle<DocumentMetadata>(resp);
}

export async function saveDocument(documentId: string, save: boolean): Promise<DocumentMetadata> {
  const resp = await fetch(`${API_BASE_URL}/v1/documents/${documentId}/save`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', ...(await authHeaders()) },
    body: JSON.stringify({ save }),
  });
  return handle<DocumentMetadata>(resp);
}

export async function listSavedDocuments(): Promise<DocumentMetadata[]> {
  const resp = await fetch(`${API_BASE_URL}/v1/documents?saved_only=true`, {
    headers: await authHeaders(),
  });
  return handle<DocumentMetadata[]>(resp);
}

export async function getUsage(): Promise<UsageSnapshot> {
  const resp = await fetch(`${API_BASE_URL}/v1/usage/current`, {
    headers: await authHeaders(),
  });
  return handle<UsageSnapshot>(resp);
}
