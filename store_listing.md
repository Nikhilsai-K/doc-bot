# Chrome Web Store listing — LinguaDoc

Copy-paste the fields below into the Chrome Web Store dashboard. Screenshots specifications and the demo video shot list are at the bottom.

---

## Name
LinguaDoc — Chat with any document

## Summary (132 chars max)
Chat with any PDF in your own language. Japanese ↔ English, OCR, citations, privacy-first. For tax forms, contracts, research docs.

## Category
Productivity

## Description (up to 16,000 chars)

**LinguaDoc** turns any PDF open in Chrome into something you can actually talk to — in your language.

Open a 30-page Japanese tax form. Click the LinguaDoc icon. The sidebar slides in. Type:

> “What is this document asking me to do?”

LinguaDoc reads the original Japanese, answers in English, and shows exactly which paragraph it’s quoting. Click a citation to scroll the PDF to the source.

**What you can do**
- Chat with any PDF — text-based or scanned (OCR built in).
- Get answers in your language — 15 languages at launch including English, Japanese, Korean, Chinese, Spanish, French, German, Hindi, Arabic.
- See citations on every claim — click to jump to the source.
- Save documents to your library (Pro) — come back and re-chat anytime.

**Privacy-first**
- Your documents are **not stored** unless you explicitly turn on “Save to library.”
- Ephemeral documents are deleted within 1 hour.
- All data encrypted in transit (TLS 1.3) and at rest (AES-256).
- We never log document content.

**Who it’s for**
- Foreign workers in Japan dealing with tax forms, HR docs, rental agreements, medical bills.
- International students reading Japanese syllabi, admin docs, research papers.
- Business travelers with Japanese contracts or invoices.
- Japanese professionals reading English technical docs.

**Pricing**
- Free: 20 documents/day, OCR limited to 10 pages per doc.
- Pro ($9/month): unlimited documents, unlimited OCR, save to library, persistent chat history.

**Support & feedback**
hello@linguadoc.app — we read every email.

## Permission justifications (paste into the permission-justification text boxes)

**activeTab**
When you click the LinguaDoc icon on a tab, we read the URL of the currently-visible PDF to fetch its bytes for local text extraction. This avoids requiring the broader `tabs` permission.

**storage**
We persist your language preference, an onboarding flag, and a short-lived sign-in token so you don’t have to re-authenticate on every click.

**scripting**
If the content script has not yet been injected on a page (e.g. you just navigated there), we inject it on-demand so the sidebar can open on the first click.

**webRequest (read-only)**
We observe response headers to detect when a PDF loads in the active tab. We do not block or modify any requests and we do not read response bodies via `webRequest`.

**Host permissions (`<all_urls>`)**
PDFs live everywhere — tax agencies, HR portals, cloud drives, intranets. We need to work across sites. We do not read content from non-PDF pages. The content script’s only interactions with the host page are: injecting the sidebar, fetching the PDF URL you’re viewing, and scrolling to a citation when you click one.

**Single-purpose description**
LinguaDoc has a single purpose: letting you chat, in your language, with the document you are viewing in your browser. Every permission above directly supports that purpose.

## Data disclosure (Privacy Practices tab)

- Personal identifiers: email (via Clerk).
- User activity: chat messages (stored for ≤ 1 hour for ephemeral docs; until deletion for saved docs).
- Website content: PDF text (ephemeral or opt-in saved).
- We do **not** sell or share user data with third parties. We use subprocessors (Anthropic, Voyage, Cohere, Mistral, Qdrant, AWS, Clerk, Stripe) strictly to deliver the service.
- Data is encrypted in transit and at rest.
- Users can delete data any time from the dashboard.

## Support & privacy URLs

- Support email: `hello@linguadoc.app`
- Privacy policy: `https://linguadoc.app/privacy`
- Terms of service: `https://linguadoc.app/terms`

---

## Screenshots (5 × 1280×800)

1. **Onboarding with a Japanese tax form** — user just installed, sidebar shows the onboarding card with 3 suggested questions overlaying a blurred 確定申告書B PDF.
2. **Mid-chat** — sidebar with the question *"What is this document asking me to do?"* and a streamed English answer with two citation chips.
3. **Citation click** — citation chip tooltip showing the Japanese source quotation; PDF scrolled to page 3 behind.
4. **Saved library (dashboard)** — linguadoc.app/dashboard with 4 saved documents and today's usage.
5. **Settings / language selector** — sidebar showing the 15-language dropdown, privacy-first banner.

## 30-second demo video — shot list

1. (0:00–0:04) User opens a Japanese tax PDF in Chrome.
2. (0:04–0:07) Clicks the LinguaDoc icon; sidebar slides in.
3. (0:07–0:12) Types *"What is this document asking me to do?"*
4. (0:12–0:22) Answer streams in English, citation chips appear.
5. (0:22–0:27) User clicks a citation; PDF scrolls to page 3 with a highlight.
6. (0:27–0:30) End card: *"LinguaDoc — chat with any document, in your language. Free for 20 docs/day."*

## Pre-submission checklist

- [ ] Privacy policy live at `linguadoc.app/privacy`.
- [ ] Terms live at `linguadoc.app/terms`.
- [ ] `hello@linguadoc.app` mailbox active.
- [ ] No debug endpoints in the production bundle (`docs_url=None` when `ENVIRONMENT=production` ✓).
- [ ] No sample keys in the shipped extension (`.env.production` uses real keys at build time; `.env.example` stays out of `dist/`).
- [ ] Extension dist <5 MB excluding source maps (enforced in CI). Chrome Web Store accepts up to 100 MB but small bundles load faster.
- [ ] Tested on Chrome, Edge, Brave with at least one text PDF and one scanned PDF.
- [ ] `web-ext lint` produces zero errors on `apps/extension/dist`.
