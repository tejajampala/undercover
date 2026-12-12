"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, closing
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException

from backend import db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    db.init()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


def connection() -> Iterator[sqlite3.Connection]:
    with closing(db.connect()) as conn, conn:
        yield conn


Db = Annotated[sqlite3.Connection, Depends(connection)]

CLAIM_ROWS = """
SELECT claims.claim_id, claims.status, claims.data, customers.data AS customer,
       decisions.decision, decisions.payout, payments.amount AS paid
FROM claims
JOIN customers USING (customer_id)
LEFT JOIN decisions USING (claim_id)
LEFT JOIN payments USING (claim_id)
"""


def find(conn: sqlite3.Connection, sql: str, key: str, what: str) -> sqlite3.Row:
    row = conn.execute(sql, (key,)).fetchone()
    if row is None:
        raise HTTPException(404, f"No {what} {key}")
    return row


def summary(row: sqlite3.Row) -> dict[str, Any]:
    claim = json.loads(row["data"])
    return {
        "claim_id": row["claim_id"],
        "customer_name": json.loads(row["customer"])["name"],
        "claim_type": claim["claim_type"],
        "summary": claim["summary"],
        "submitted_on": claim["submitted_on"],
        "amount_claimed": claim["amount_claimed"],
        "status": row["status"],
        "decision": row["decision"],
        "payout": row["payout"],
        "paid": row["paid"] is not None,
    }


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims(conn: Db) -> list[dict[str, Any]]:
    """List the claims queue in order, with where each claim stands."""
    rows = conn.execute(CLAIM_ROWS + "ORDER BY claims.position").fetchall()
    return [summary(row) for row in rows]


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str, conn: Db) -> dict[str, Any]:
    """Get a claim in full: the story, the items, the documents and any decision."""
    row = find(conn, CLAIM_ROWS + "WHERE claim_id = ?", claim_id, "claim")
    return json.loads(row["data"]) | summary(row)


@app.get("/api/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str, conn: Db) -> dict[str, Any]:
    """Get a policy with its plan's limits and the details of its add-ons."""
    row = find(
        conn, "SELECT data FROM policies WHERE policy_id = ?", policy_id, "policy"
    )
    policy = json.loads(row["data"])
    plan = conn.execute("SELECT data FROM plans WHERE plan = ?", (policy["plan"],))
    add_ons = conn.execute("SELECT add_on, data FROM add_ons").fetchall()
    return policy | {
        "plan_details": json.loads(plan.fetchone()["data"]),
        "add_on_details": [
            json.loads(a["data"]) for a in add_ons if a["add_on"] in policy["add_ons"]
        ],
    }


@app.get("/api/customers/{customer_id}", operation_id="get_customer")
def get_customer(customer_id: str, conn: Db) -> dict[str, Any]:
    """Get a customer with their claim history."""
    sql = "SELECT data FROM customers WHERE customer_id = ?"
    return json.loads(find(conn, sql, customer_id, "customer")["data"])


@app.get("/api/policy-wording", operation_id="get_policy_wording")
def get_policy_wording() -> dict[str, str]:
    """Get the policy wording, the contract that decisions follow."""
    return {"policy_wording": (db.DATA / "policy_wording.md").read_text("utf-8")}


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers(conn: Db) -> list[dict[str, Any]]:
    """List the claims handlers."""
    rows = conn.execute("SELECT data FROM handlers ORDER BY handler_id").fetchall()
    return [json.loads(row["data"]) for row in rows]
