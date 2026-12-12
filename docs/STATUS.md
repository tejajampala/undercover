# Status

The pilot, in progress (see `docs/PLAN.md`).

- `backend/`: FastAPI on SQLite. The database (`backend/undercover.db`, or `UNDERCOVER_DB`) is seeded from `data/` on first start, never from `data/evals/`. Read routes for the queue, claims, policies (with plan limits and add-ons), customers (with claim history), the policy wording and the handlers.
- `agent/`: the skeleton's entry point `run(claim_id, thread_id)`, with one tool that calls the health route
- `dashboard/`: one page that shows whether the backend is up
- `e2e/`: one test of that page

## Commands

- `npm run dev`: the backend on port 8000 and the dashboard on port 5173
- `uv run -m backend.seed`: rebuild the database from `data/`, putting every claim back in the queue
- `npm run check`: every check
