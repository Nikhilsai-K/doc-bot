// Minimal chrome API stubs so sidebar code can import without blowing up in tests.
(globalThis as unknown as { chrome: unknown }).chrome = {
  storage: {
    local: {
      get: async () => ({}),
      set: async () => undefined,
    },
  },
  runtime: {
    connect: () => ({
      onMessage: { addListener: () => undefined },
      postMessage: () => undefined,
      disconnect: () => undefined,
    }),
    getURL: (path: string) => `chrome-extension://stub/${path}`,
    onMessage: { addListener: () => undefined },
  },
  tabs: { create: () => undefined, sendMessage: async () => undefined },
};
