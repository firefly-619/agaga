import path from "node:path";
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    setupFiles: [path.resolve(__dirname, "src/renderer/src/test/setup.ts")],
    include: ["src/renderer/src/**/*.test.ts", "src/renderer/src/**/*.test.tsx"],
    coverage: {
      reporter: ["text", "html"],
    },
  },
});
