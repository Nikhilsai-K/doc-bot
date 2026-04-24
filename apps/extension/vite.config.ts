import { crx, type ManifestV3Export } from '@crxjs/vite-plugin';
import react from '@vitejs/plugin-react';
import { resolve } from 'node:path';
import { defineConfig } from 'vite';

import manifestJson from './manifest.json';

const manifest = manifestJson as ManifestV3Export;

export default defineConfig({
  plugins: [react(), crx({ manifest: manifest })],
  resolve: {
    alias: {
      '@linguadoc/shared-types': resolve(__dirname, '../../packages/shared-types/src'),
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: process.env.NODE_ENV !== 'production',
    target: 'es2022',
    minify: 'esbuild',
    rollupOptions: {
      input: {
        sidebar: resolve(__dirname, 'src/sidebar/index.html'),
      },
      output: {
        manualChunks: {
          'pdfjs': ['pdfjs-dist/legacy/build/pdf.mjs'],
          'react-vendor': ['react', 'react-dom'],
          'clerk': ['@clerk/chrome-extension'],
        },
      },
    },
    chunkSizeWarningLimit: 2048,
  },
  server: {
    port: 5173,
    strictPort: true,
  },
});
