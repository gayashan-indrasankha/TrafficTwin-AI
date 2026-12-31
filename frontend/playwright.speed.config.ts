import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

// Local smoke journey against the prepared observations and frozen models.
// TT_DATA_DIR may be supplied by the environment or the backend's root .env.
const state = mkdtempSync(join(tmpdir(), "tt035-"));
const python = process.platform === "win32" ? ".venv\\Scripts\\python.exe" : ".venv/bin/python";

export default defineConfig({
  testDir: "./integration", testMatch: "forecast-speed.pw.ts", timeout: 120_000, workers: 1, reporter: "list",
  use: { ...devices["Desktop Chrome"], channel: "chromium", baseURL: "http://127.0.0.1:3195" },
  webServer: [
    { cwd: resolve(import.meta.dirname, ".."),
      command: `${python} -m uvicorn backend.app.main:create_app --factory --host 127.0.0.1 --port 8195`,
      env: { TT_DATABASE_PATH: join(state, "jobs.sqlite3") }, url: "http://127.0.0.1:8195/api/v1/health", timeout: 90_000 },
    { command: "node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3195",
      env: { API_BASE_URL: "http://127.0.0.1:8195" }, url: "http://127.0.0.1:3195" },
  ],
});
