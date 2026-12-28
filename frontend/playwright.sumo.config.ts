import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const state = mkdtempSync(join(tmpdir(), "tt090-"));
const python = process.platform === "win32" ? ".venv\\Scripts\\python.exe" : ".venv/bin/python";

export default defineConfig({
  testDir: "./integration",
  testMatch: "six-node.pw.ts",
  timeout: 120_000,
  workers: 1,
  reporter: "list",
  use: {
    ...devices["Desktop Chrome"], channel: "chromium", baseURL: "http://127.0.0.1:3190",
    launchOptions: { executablePath: process.env.TT_CHROMIUM_PATH },
  },
  webServer: [
    {
      cwd: resolve(import.meta.dirname, ".."),
      command: `${python} -m uvicorn backend.app.main:create_app --factory --host 127.0.0.1 --port 8190`,
      env: { TT_DATABASE_PATH: join(state, "jobs.sqlite3"), TT_SIMULATION_DIR: state, TT_DATA_DIR: state },
      url: "http://127.0.0.1:8190/api/v1/health",
      timeout: 90_000,
    },
    {
      command: "node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3190",
      env: { API_BASE_URL: "http://127.0.0.1:8190" },
      url: "http://127.0.0.1:3190",
    },
  ],
});
