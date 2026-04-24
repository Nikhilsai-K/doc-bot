import './globals.css';

import type { Metadata } from 'next';
import { ClerkProvider } from '@clerk/nextjs';

import { Providers } from './providers';

export const metadata: Metadata = {
  metadataBase: new URL('https://linguadoc.app'),
  title: 'LinguaDoc — Chat with any document in your language',
  description:
    'LinguaDoc is a Chromium browser extension that lets you chat with any PDF or document in your own language. Japanese ↔ English, with citations, OCR, and privacy-first.',
  openGraph: {
    title: 'LinguaDoc — Chat with any document in your language',
    description:
      'Chat with any PDF or document in your own language. Citations, OCR, and privacy-first.',
    type: 'website',
    url: 'https://linguadoc.app',
  },
  twitter: { card: 'summary_large_image', title: 'LinguaDoc' },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const hasClerk = !!process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY;
  const inner = (
    <html lang="en">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
  return hasClerk ? <ClerkProvider>{inner}</ClerkProvider> : inner;
}
