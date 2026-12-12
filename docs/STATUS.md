# Status

The pilot, in progress (see `docs/PLAN.md`).

- `backend/`: FastAPI on SQLite. The database (`backend/undercover.db`, or `UNDERCOVER_DB`) is seeded from `data/` on first start, never from `data/evals/`. Read routes for the queue, claims, policies (with plan limits and add-ons), customers (with claim history), the policy wording and the handlers. Write routes to start a claim, record the agent's steps, decide, pay and sign off. A payout over the $1,000 limit in `data/company.json` waits for a handler's sign-off: `pay_claim` refuses it with a 403, and `sign_off_claim` pays it.
- `agent/`: the UnderCover Agent, LangChain's `create_agent` on OpenRouter (GPT-6 Luna at low reasoning effort, or `MODEL_NAME`). `run(claim_id, thread_id)` starts the claim, takes its instructions from `GET /api/instructions` (the file `backend/instructions.md`), and records each tool call, tool result and message as a step. Its tools read the claim, policy, customer and policy wording, decide and pay, all through the API.
- `dashboard/`: React in the brand's fonts and colors, light and dark. The queue with counts by status, a claim's page (the agent's decision with its reason, policy section and payment; the sign-off for payouts over $1,000; the agent's steps as it works; the claim, its policy and the customer's earlier claims) and the agent's instructions, read only. It polls the API every two seconds.
- `e2e/`: Playwright tests on servers of their own (backend on port 8100 with a fresh database at `e2e/undercover-e2e.db`, dashboard on port 5174), so they never touch the database `npm run dev` uses

## Commands

- `npm run dev`: the backend on port 8000 and the dashboard on port 5173
- `uv run -m agent`: work every waiting claim in queue order (needs the backend running)
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.seed`: rebuild the database from `data/`, putting every claim back in the queue
- `npm run check`: every check
