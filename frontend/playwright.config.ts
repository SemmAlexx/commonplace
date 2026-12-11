import { defineConfig } from "@playwright/test";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("../", import.meta.url));
export default defineConfig({
  testDir: "./tests",
  testMatch: process.env.COMMONPLACE_QUOTES_CI
    ? "**/quotes.spec.ts"
    : "**/workflow.spec.ts",
  workers: 1,
  retries: 0,
  timeout: 45000,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:8903",
    viewport: { width: 1440, height: 1000 },
    reducedMotion: "reduce",
    launchOptions: { chromiumSandbox: true },
  },
  webServer: {
    command:
      "HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false .venv/bin/python -m citedesk " +
      (process.env.COMMONPLACE_QUOTES_CI ? "" : "--generator ") +
      "--port 8903 --data-dir .artifacts/e2e-" +
      Date.now(),
    cwd: root,
    url: "http://127.0.0.1:8903/api/health",
    reuseExistingServer: false,
    timeout: 30000,
  },
});
