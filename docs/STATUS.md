# Status

The pilot is built (see `docs/PLAN.md`): the backend, the UnderCover Agent and the dashboard.

- `backend/`: FastAPI on SQLite. The database (`backend/undercover.db`, or the path in `UNDERCOVER_DB`) is seeded from `data/` on first start, never from `data/evals/`. The routes read the queue, claims, policies (with plan limits and add-ons), customers (with claim history), the policy wording, the handlers and the agent's instructions (`backend/instructions.md`). They also start a claim, record the agent's steps, decide, pay and sign off. A payout over the $1,000 limit in `data/company.json` waits for a handler's sign-off: `pay_claim` refuses it with a 403, and `sign_off_claim` pays it.
- `agent/`: the UnderCover Agent, LangChain's `create_agent` on OpenRouter (GPT-6 Luna at low reasoning effort, or `MODEL_NAME`). `run(claim_id, thread_id)` starts the claim, takes its instructions from `GET /api/instructions`, and records each tool call, tool result and message as a step. Its tools read the claim, policy, customer and policy wording, then decide and pay, all through the API.
- `dashboard/`: React in the brand's fonts and colors, light and dark. It has three pages. The queue shows counts by status. A claim's page shows the agent's decision with its reason, policy section and payment, the sign-off for payouts over $1,000, the agent's steps as it works, and the claim, its policy and the customer's earlier claims. The instructions page shows the agent's instructions, read only. It polls the API every two seconds.
- `e2e/`: Playwright tests on servers of their own, so they never touch the database `npm run dev` uses: a backend on port 8100 with a fresh database at `e2e/undercover-e2e.db`, and a dashboard on port 5174.

## Commands

- `npm run dev`: the backend on port 8000 and the dashboard at http://localhost:5173
- `uv run -m agent`: work every waiting claim in queue order (with `npm run dev` running)
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.seed`: rebuild the database from `data/`, putting every claim back in the queue
- `npm run check`: every check

## The API

| Operation | Route |
|---|---|
| `health` | `GET /api/health` |
| `list_claims` | `GET /api/claims` |
| `get_claim` | `GET /api/claims/{claim_id}` |
| `get_policy` | `GET /api/policies/{policy_id}` |
| `get_customer` | `GET /api/customers/{customer_id}` |
| `get_policy_wording` | `GET /api/policy-wording` |
| `get_instructions` | `GET /api/instructions` |
| `list_handlers` | `GET /api/handlers` |
| `start_claim` | `POST /api/claims/{claim_id}/start` |
| `record_step` | `POST /api/claims/{claim_id}/steps` |
| `list_steps` | `GET /api/claims/{claim_id}/steps` |
| `decide_claim` | `POST /api/claims/{claim_id}/decision` |
| `pay_claim` | `POST /api/claims/{claim_id}/pay` |
| `sign_off_claim` | `POST /api/claims/{claim_id}/sign-off` |

## Notes

- A run of the real agent on CLM-1001 and CLM-1003 decided both as expected. CLM-1003's $3,750.00 approval was refused payment until sign-off.
- The agent's runs aren't evaluated against the handlers' decisions yet.
