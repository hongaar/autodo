import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Built into the Python web adapter, which serves it at the root. Built files are not committed.
const outDir = fileURLToPath(new URL("../backend/autodo/adapters/web/built", import.meta.url));

// `scripts/ui preview` sets AUTODO_API to the instance it seeded (DEV-004).
const api = process.env.AUTODO_API ?? "https://localhost:8443";

// The instance accepts a change only from its own origin (WEB-004), so the proxy presents its host
// and origin.
function apiProxy(target: string) {
  return {
    target,
    secure: false,
    changeOrigin: true,
    configure: (proxy: { on: (event: "proxyReq", f: (req: ProxyRequest) => void) => void }) =>
      proxy.on("proxyReq", (req) => {
        if (req.getHeader("origin")) req.setHeader("origin", target);
      }),
  };
}

interface ProxyRequest {
  getHeader(name: string): unknown;
  setHeader(name: string, value: string): void;
}

export default defineConfig({
  base: "/",
  plugins: [react()],
  build: { outDir, emptyOutDir: true, assetsInlineLimit: 0, cssCodeSplit: false },
  server: {
    proxy: process.env.VITE_MOCK ? undefined : { "/api": apiProxy(api) },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    css: false,
  },
});
