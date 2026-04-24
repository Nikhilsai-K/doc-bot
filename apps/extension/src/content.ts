/**
 * Content script: mounts the sidebar iframe and handles page-side PDF interactions.
 */

const SIDEBAR_ID = 'linguadoc-sidebar-root';
const IFRAME_ID = 'linguadoc-sidebar-frame';

function ensureSidebar(initialPdfUrl: string): HTMLElement {
  let root = document.getElementById(SIDEBAR_ID);
  if (root) return root;

  root = document.createElement('div');
  root.id = SIDEBAR_ID;
  Object.assign(root.style, {
    position: 'fixed',
    top: '0',
    right: '0',
    width: '420px',
    maxWidth: '90vw',
    height: '100vh',
    zIndex: '2147483647',
    boxShadow: '-4px 0 24px rgba(0,0,0,0.08)',
    background: '#fff',
    transition: 'transform 220ms ease',
    transform: 'translateX(100%)',
  } satisfies Partial<CSSStyleDeclaration>);

  const iframe = document.createElement('iframe');
  iframe.id = IFRAME_ID;
  iframe.src = chrome.runtime.getURL(
    `src/sidebar/index.html?pdf=${encodeURIComponent(initialPdfUrl)}`,
  );
  iframe.allow = 'clipboard-write';
  Object.assign(iframe.style, {
    width: '100%',
    height: '100%',
    border: 'none',
  });
  root.appendChild(iframe);
  document.body.appendChild(root);

  requestAnimationFrame(() => {
    root!.style.transform = 'translateX(0)';
  });
  return root;
}

function closeSidebar(): void {
  const root = document.getElementById(SIDEBAR_ID);
  if (!root) return;
  root.style.transform = 'translateX(100%)';
  setTimeout(() => root.remove(), 240);
}

function scrollToPage(page: number): void {
  // Chrome's built-in PDF viewer supports #page=N to jump to a page.
  const current = new URL(location.href);
  if (current.hash.includes('page=')) {
    current.hash = current.hash.replace(/page=\d+/, `page=${page}`);
  } else {
    current.hash = `page=${page}`;
  }
  history.replaceState(null, '', current.toString());
  // Force a soft scroll in cases where the viewer ignores hash changes.
  location.replace(current.toString());
}

async function fetchPdfBytes(url: string): Promise<ArrayBuffer | null> {
  try {
    const resp = await fetch(url, { credentials: 'include' });
    if (!resp.ok) return null;
    return await resp.arrayBuffer();
  } catch {
    return null;
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg?.type === 'OPEN_SIDEBAR') {
    ensureSidebar(msg.pdfUrl ?? location.href);
    sendResponse({ ok: true });
  } else if (msg?.type === 'CLOSE_SIDEBAR') {
    closeSidebar();
    sendResponse({ ok: true });
  } else if (msg?.type === 'SCROLL_TO_CITATION') {
    scrollToPage(msg.page);
    sendResponse({ ok: true });
  } else if (msg?.type === 'FETCH_PDF_BYTES') {
    fetchPdfBytes(msg.url).then((buf) => {
      if (!buf) {
        sendResponse({ ok: false });
      } else {
        // Transfer via runtime messaging is limited in size; we send as base64
        // chunks via window.postMessage directly to the iframe.
        const iframe = document.getElementById(IFRAME_ID) as HTMLIFrameElement | null;
        if (iframe && iframe.contentWindow) {
          iframe.contentWindow.postMessage(
            { type: 'PDF_BYTES', url: msg.url, buffer: new Uint8Array(buf) },
            '*',
            [buf],
          );
        }
        sendResponse({ ok: true, size: buf.byteLength });
      }
    });
    return true; // async response
  }
  return false;
});

// Bridge window messages from the sidebar iframe back into extension messaging
// (e.g. the sidebar asking the page to scroll to a citation).
window.addEventListener('message', (evt) => {
  const data = evt.data;
  if (!data || typeof data !== 'object') return;
  if (data.type === 'SIDEBAR_SCROLL_TO_CITATION' && typeof data.page === 'number') {
    scrollToPage(data.page);
  } else if (data.type === 'SIDEBAR_REQUEST_PDF' && typeof data.url === 'string') {
    fetchPdfBytes(data.url).then((buf) => {
      if (!buf) return;
      const iframe = document.getElementById(IFRAME_ID) as HTMLIFrameElement | null;
      iframe?.contentWindow?.postMessage(
        { type: 'PDF_BYTES', url: data.url, buffer: new Uint8Array(buf) },
        '*',
      );
    });
  }
});
