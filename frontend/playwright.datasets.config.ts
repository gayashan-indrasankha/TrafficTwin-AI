import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const state = mkdtempSync(join(tmpdir(), "tt092-"));
const root = resolve(import.meta.dirname, "..");
const python = process.platform === "win32" ? ".venv\\Scripts\\python.exe" : ".venv/bin/python";

export default defineConfig({
  testDir: "./integration", testMatch: "datasets.pw.ts", timeout: 90_000, workers: 1, reporter: "list",
  use: { ...devices["Desktop Chrome"], channel: "chromium", baseURL: "http://127.0.0.1:3197" },
  webServer: [
    { cwd: root, command: `${python} -m uvicorn backend.app.main:create_app --factory --host 127.0.0.1 --port 8197`,
      env: { TT_DATABASE_PATH: join(state, "jobs.sqlite3"), TT_DATA_DIR: state,
        TT_ARTIFACTS_DIR: join(root, "artifacts"), TT_MANIFESTS_DIR: join(root, "data/manifests") },
      url: "http://127.0.0.1:8197/api/v1/health", timeout: 90_000 },
    { command: "node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3197",
      env: { API_BASE_URL: "http://127.0.0.1:8197" }, url: "http://127.0.0.1:3197" },
  ],
});
