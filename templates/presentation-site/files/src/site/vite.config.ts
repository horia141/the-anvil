import { reactRouter } from "@react-router/dev/vite";
import { defineConfig } from "vitest/config";

export default defineConfig({
  // The tests use the components as they are, without the router's build.
  plugins: [process.env.VITEST ? [] : reactRouter()],
  resolve: { tsconfigPaths: true },
  // Has the dev server find every package at the start. Otherwise it finds some while the
  // first page loads, and that page breaks.
  optimizeDeps: { entries: ["app/**/*.{ts,tsx}", "!app/**/*.test.{ts,tsx}"] },
  test: {
    environment: "happy-dom",
    include: ["app/**/*.test.{ts,tsx}"],
    setupFiles: ["./vitest.setup.ts"],
  },
});
