import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// En local, la porte qualité du plugin mesure elle-même la couverture (100 % du code modifié,
// 80 % global) et donne le détail ligne par ligne. En CI (variable CI=true), Vitest applique
// les seuils globaux ci-dessous. Ne pas abaisser ces valeurs sans décision écrite (ADR).
export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    globals: false, // imports explicites : import { test, expect } from "vitest"
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.{test,spec}.{ts,tsx}"],
    restoreMocks: true,
    coverage: {
      provider: "v8",
      reporter: ["text-summary", "lcov"],
      reportsDirectory: "coverage",
      include: ["src/**/*.{ts,tsx}"],
      exclude: ["src/**/*.{test,spec}.{ts,tsx}", "src/test/**", "src/main.tsx", "src/**/*.d.ts"],
      thresholds: process.env.CI ? { lines: 80, branches: 80, functions: 80, statements: 80 } : undefined,
    },
  },
});
