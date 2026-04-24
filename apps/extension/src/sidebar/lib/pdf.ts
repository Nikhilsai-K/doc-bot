import type { ExtractedPage, ExtractResult } from '../../workers/pdf.worker';

export interface PdfExtraction {
  pages: ExtractedPage[];
  looksScanned: boolean;
}

export async function extractPdf(buffer: ArrayBuffer): Promise<PdfExtraction> {
  // Vite+crxjs handles the ?worker query to bundle the worker correctly.
  const worker = new Worker(
    new URL('../../workers/pdf.worker.ts', import.meta.url),
    { type: 'module' },
  );
  const id = crypto.randomUUID();
  return new Promise((resolve, reject) => {
    const timeout = window.setTimeout(() => {
      worker.terminate();
      reject(new Error('PDF extraction timed out after 60s.'));
    }, 60000);
    worker.onmessage = (e: MessageEvent) => {
      const data = e.data;
      if (data?.id !== id) return;
      window.clearTimeout(timeout);
      if (data.type === 'EXTRACT_RESULT') {
        const res = data as ExtractResult;
        resolve({ pages: res.pages, looksScanned: res.looksScanned });
      } else {
        reject(new Error(data.message ?? 'PDF extraction failed.'));
      }
      worker.terminate();
    };
    worker.onerror = (e) => {
      window.clearTimeout(timeout);
      worker.terminate();
      reject(e.error ?? new Error('PDF worker error.'));
    };
    worker.postMessage({ type: 'EXTRACT', id, buffer }, [buffer]);
  });
}

export async function fetchPdfBytes(url: string): Promise<ArrayBuffer> {
  // Ask the content script (parent window) for the bytes so we inherit
  // cookie-auth for PDFs behind logins (Gmail preview, intranets).
  return new Promise((resolve, reject) => {
    const timeout = window.setTimeout(() => {
      window.removeEventListener('message', onMsg);
      reject(new Error('Timed out fetching PDF bytes.'));
    }, 20000);
    const onMsg = (evt: MessageEvent) => {
      const data = evt.data;
      if (data?.type === 'PDF_BYTES' && data.url === url) {
        window.clearTimeout(timeout);
        window.removeEventListener('message', onMsg);
        if (data.buffer instanceof Uint8Array) {
          resolve(data.buffer.buffer.slice(0));
        } else if (data.buffer instanceof ArrayBuffer) {
          resolve(data.buffer);
        } else {
          reject(new Error('Received unexpected PDF payload.'));
        }
      }
    };
    window.addEventListener('message', onMsg);
    window.parent.postMessage({ type: 'SIDEBAR_REQUEST_PDF', url }, '*');
  });
}
