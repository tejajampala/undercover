import { defineConfig } from "@playwright/test";

// The tests run on servers of their own, with a fresh database, so they never
// change the claims in the database that npm run dev uses.
const backend = "http://127.0.0.1:8100";

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  use: { baseURL: "http://localhost:5174" },
  webServer: [
    {
      command:
        "uv run -m backend.seed && uv run -m uvicorn backend.main:app --port 8100",
      url: `${backend}/api/health`,
      env: { UNDERCOVER_DB: "e2e/undercover-e2e.db" },
      reuseExistingServer: false,
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort --bypass-lock",
      url: "http://localhost:5174",
      env: { BACKEND_URL: backend },
      reuseExistingServer: false,
    },
  ],
});
