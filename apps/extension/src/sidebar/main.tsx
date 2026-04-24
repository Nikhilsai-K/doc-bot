import './styles.css';

import { ClerkProvider } from '@clerk/chrome-extension';
import React from 'react';
import ReactDOM from 'react-dom/client';

import App from './App';

const publishableKey = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY as string | undefined;

function Root() {
  const inner = <App />;
  if (!publishableKey) {
    return inner;
  }
  return (
    <ClerkProvider
      publishableKey={publishableKey}
      syncHost={import.meta.env.VITE_APP_BASE_URL as string | undefined}
    >
      {inner}
    </ClerkProvider>
  );
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <Root />
  </React.StrictMode>,
);
