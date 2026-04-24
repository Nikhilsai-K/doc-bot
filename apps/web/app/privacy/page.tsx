import Footer from '@/components/Footer';
import Nav from '@/components/Nav';

export const metadata = { title: 'Privacy policy — LinguaDoc' };

export default function PrivacyPage() {
  return (
    <>
      <Nav />
      <main className="mx-auto max-w-3xl px-6 py-12">
        <h1 className="text-3xl font-semibold text-slate-900">Privacy policy</h1>
        <p className="mt-2 text-sm text-slate-500">Last updated: 15 January 2025</p>

        <Section title="What we collect">
          <p>
            When you use LinguaDoc we collect: (1) your email address (via Clerk), (2) the document
            content you choose to chat with, (3) your chat messages and our responses, (4) basic usage
            metadata (plan, token counts, timestamps).
          </p>
        </Section>

        <Section title="How long we keep documents">
          <p>
            By default, <strong>your documents are processed ephemerally</strong>. The document content,
            extracted text, and vector embeddings are deleted from our servers within 1 hour of your
            session, along with the file in object storage if we stored it for OCR.
          </p>
          <p className="mt-2">
            If you explicitly turn on <em>Save to library</em>, we retain the document, its embeddings,
            and your chat history until you delete them or cancel your account.
          </p>
        </Section>

        <Section title="What we log">
          <p>
            We log metadata — user id, document id, language, token counts, latency, trace id — to our
            internal observability stack (Langfuse, Sentry, BetterStack). <strong>We do not log your
            document content or your chat messages in application logs</strong>, and content fields are
            scrubbed from all error reports.
          </p>
        </Section>

        <Section title="Subprocessors">
          <ul className="list-disc pl-5">
            <li>Anthropic — LLM inference</li>
            <li>Voyage AI — embeddings</li>
            <li>Cohere — reranking</li>
            <li>Mistral — OCR (when your PDF is scanned)</li>
            <li>Qdrant Cloud — vector storage</li>
            <li>AWS (S3, RDS via Fly.io-managed Postgres) — infrastructure</li>
            <li>Clerk — authentication</li>
            <li>Stripe — payment processing</li>
            <li>Sentry, Langfuse, PostHog, BetterStack — observability</li>
            <li>Cloudflare — WAF and CDN</li>
          </ul>
        </Section>

        <Section title="Your rights">
          <p>
            You can export or delete your data at any time from the dashboard. For GDPR requests,
            email{' '}
            <a className="underline" href="mailto:privacy@linguadoc.app">
              privacy@linguadoc.app
            </a>
            .
          </p>
        </Section>

        <Section title="Security">
          <p>
            All data is encrypted in transit (TLS 1.3) and at rest (AES-256). Access is scoped by
            tenant; every request is verified against your Clerk JWT.
          </p>
        </Section>
      </main>
      <Footer />
    </>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mt-6">
      <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
      <div className="mt-2 space-y-2 text-slate-700">{children}</div>
    </section>
  );
}
