import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

// The real CCTV journey. Needs TT_DATA_DIR with the approved clip and our model, the cv-model packages and FFmpeg.
const dataDir = process.env.TT_DATA_DIR;
if (!dataDir) throw new Error("Set TT_DATA_DIR to the folder with the approved clip and the model.");
const state = mkdtempSync(join(tmpdir(), "tt054-"));
const python = process.platform === "win32" ? ".venv\\Scripts\\python.exe" : ".venv/bin/python";

export default defineConfig({
  testDir: "./integration",
  testMatch: "cctv.pw.ts",
  timeout: 600_000,
  workers: 1,
  reporter: "list",
  use: { ...devices["Desktop Chrome"], channel: "chromium", baseURL: "http://127.0.0.1:3191" },
  webServer: [
    {
      cwd: resolve(import.meta.dirname, ".."),
      command: `${python} -m uvicorn backend.app.main:create_app --factory --host 127.0.0.1 --port 8191`,
      env: { TT_DATABASE_PATH: join(state, "jobs.sqlite3"), TT_DATA_DIR: dataDir },
      url: "http://127.0.0.1:8191/api/v1/health",
      timeout: 90_000,
    },
    {
      command: "node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3191",
      env: { API_BASE_URL: "http://127.0.0.1:8191" },
      url: "http://127.0.0.1:3191",
    },
  ],
});
