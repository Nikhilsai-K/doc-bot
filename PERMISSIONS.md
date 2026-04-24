# Extension permissions — justification

This file is the canonical justification for every permission requested in `apps/extension/manifest.json`. Paste these verbatim into the Chrome Web Store permission-justification fields.

## `activeTab`

**Why:** When the user clicks the LinguaDoc icon, we read the URL of the PDF open in the current tab so we can fetch its bytes for client-side text extraction. `activeTab` avoids the much broader `tabs` permission and scopes access to only the tab the user explicitly invoked the extension on.

## `storage`

**Why:** We persist the user's language preference (`userLanguage`), an "onboarding seen" flag, and a short-lived auth token issued by Clerk. All stored values are scoped to the extension; nothing is written to the host page.

## `scripting`

**Why:** On first invocation on a given tab, the content script may not yet be injected (e.g. the user navigated from `chrome://newtab` to a PDF). We use `chrome.scripting.executeScript` as a fallback so the sidebar always opens on the first click.

## `webRequest`

**Why:** To detect that a PDF is being loaded in the current tab (by observing responses with `Content-Type: application/pdf` or URLs ending in `.pdf`). We do not block or modify any requests; the listener only records the most-recent PDF URL per tab so the sidebar can offer to chat with it. We do **not** use `webRequestBlocking` and we do not read response bodies via `webRequest`.

## `host_permissions: ["<all_urls>"]`

**Why:** PDFs can live on any website (tax agencies, HR portals, intranets, university sites, cloud drives). To be useful on day one, we must be able to inject the sidebar and fetch PDF bytes regardless of origin. We do **not** read, modify, or exfiltrate any content from non-PDF pages. The content script's only interactions with the host page are: (1) injecting the sidebar iframe on explicit user invocation, (2) fetching the PDF URL the user is viewing, and (3) scrolling the page when the user clicks a citation.

## What we do **not** request

- `tabs` — we never read other tabs.
- `history` — we never read browsing history.
- `cookies` — we never read cookies.
- `downloads`, `bookmarks`, `notifications`, `identity` — not needed.
- `declarativeNetRequest`, `proxy` — not needed.
- Remote-script loading — we ship all code in the extension bundle; no `eval`, no remote `script.src`, no dynamic `import()` from URLs.

## CSP

`"script-src 'self'; object-src 'self'"` — the MV3 default. We never inject inline scripts or remote scripts.
