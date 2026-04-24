/**
 * Web Worker that extracts text from PDF bytes using pdf.js, page by page.
 *
 * We use the legacy build of pdf.js so the whole pipeline runs in a single
 * Web Worker without a separate pdf.worker.js — required because MV3 forbids
 * dynamic worker loading from cross-origin URLs.
 */

// @ts-expect-error -- pdfjs-dist ships types but the worker-friendly build has no bundled d.ts
import * as pdfjs from 'pdfjs-dist/legacy/build/pdf.mjs';

// The legacy build does not need a separate worker; disable it explicitly.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
(pdfjs as any).GlobalWorkerOptions.workerSrc = '';

export interface ExtractRequest {
  type: 'EXTRACT';
  id: string;
  buffer: ArrayBuffer;
}

export interface ExtractedPage {
  page: number;
  text: string;
  charCount: number;
}

export interface ExtractResult {
  type: 'EXTRACT_RESULT';
  id: string;
  pages: ExtractedPage[];
  looksScanned: boolean;
}

export interface ExtractError {
  type: 'EXTRACT_ERROR';
  id: string;
  message: string;
}

self.onmessage = async (e: MessageEvent<ExtractRequest>) => {
  const req = e.data;
  if (req?.type !== 'EXTRACT') return;
  try {
    const pdf = await pdfjs.getDocument({ data: req.buffer, isEvalSupported: false }).promise;
    const pages: ExtractedPage[] = [];
    const sampleIndices = [
      0,
      Math.floor(pdf.numPages / 2),
      pdf.numPages - 1,
    ].filter((n, i, a) => n >= 0 && a.indexOf(n) === i);
    let sampleChars = 0;
    for (let i = 1; i <= pdf.numPages; i++) {
      const page = await pdf.getPage(i);
      const content = await page.getTextContent();
      const text = content.items
        .map((it: { str?: string }) => it.str ?? '')
        .join(' ')
        .replace(/[ \t]+\n/g, '\n')
        .trim();
      pages.push({ page: i, text, charCount: text.length });
      if (sampleIndices.includes(i - 1)) sampleChars += text.length;
    }
    const sampleAvg = sampleChars / Math.max(1, sampleIndices.length);
    const looksScanned = sampleAvg < 100 && pdf.numPages >= 1;
    const result: ExtractResult = {
      type: 'EXTRACT_RESULT',
      id: req.id,
      pages,
      looksScanned,
    };
    (self as unknown as Worker).postMessage(result);
  } catch (err) {
    const error: ExtractError = {
      type: 'EXTRACT_ERROR',
      id: req.id,
      message: (err as Error).message ?? 'PDF extraction failed.',
    };
    (self as unknown as Worker).postMessage(error);
  }
};
