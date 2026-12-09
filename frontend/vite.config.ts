import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Built into the Python web adapter, which serves it under /next/ (design D2). Built files are not committed.
const outDir = fileURLToPath(new URL("../src/autodo/adapters/web/next", import.meta.url));

export default defineConfig({
  base: "/next/",
  plugins: [react()],
  build: { outDir, emptyOutDir: true, assetsInlineLimit: 0, cssCodeSplit: false },
  server: {
    proxy: process.env.VITE_MOCK
      ? undefined
      : { "/api": { target: "https://localhost:8443", secure: false } },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    css: false,
  },
});
