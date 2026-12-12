"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal, Self

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator

from backend import db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    db.init()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)

INSTRUCTIONS = Path(__file__).resolve().parent / "instructions.md"


def connection() -> Iterator[sqlite3.Connection]:
    with closing(db.connect()) as conn, conn:
        yield conn


Db = Annotated[sqlite3.Connection, Depends(connection)]

CLAIM_ROWS = """
SELECT claims.claim_id, claims.status, claims.data, customers.data AS customer,
       decisions.decision, decisions.payout, decisions.reason,
       decisions.policy_section, decisions.decided_at, decisions.signed_off_at,
       handlers.data AS signer, payments.amount AS paid, payments.paid_at
FROM claims
JOIN customers USING (customer_id)
LEFT JOIN decisions USING (claim_id)
LEFT JOIN handlers ON handlers.handler_id = decisions.signed_off_by
LEFT JOIN payments USING (claim_id)
"""

STATUS_LABELS = {
    "waiting": "waiting",
    "in_progress": "in progress",
    "awaiting_signoff": "waiting for sign-off",
    "decided": "decided",
}


class Step(BaseModel):
    kind: Literal["tool_call", "tool_result", "message"]
    content: str


class Decision(BaseModel):
    decision: Literal["approve", "decline", "refer"]
    payout: float = Field(ge=0)
    reason: str = Field(min_length=1)
    policy_section: str = Field(min_length=1)

    @model_validator(mode="after")
    def payout_fits_decision(self) -> Self:
        if self.decision == "approve" and self.payout == 0:
            raise ValueError("An approval needs a payout above $0.00")
        if self.decision != "approve" and self.payout > 0:
            raise ValueError("A decline or referral has a payout of $0.00")
        return self


class Payment(BaseModel):
    amount: float = Field(gt=0)


class SignOff(BaseModel):
    handler_id: str


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def money(amount: float) -> str:
    return f"${amount:,.2f}"


def approval_limit(conn: sqlite3.Connection) -> float:
    company = conn.execute("SELECT data FROM company").fetchone()
    return json.loads(company["data"])["payout_approval_limit"]


def status_of(conn: sqlite3.Connection, claim_id: str) -> str:
    sql = "SELECT status FROM claims WHERE claim_id = ?"
    return find(conn, sql, claim_id, "claim")["status"]


def set_status(conn: sqlite3.Connection, claim_id: str, status: str) -> None:
    conn.execute("UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id))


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
    return (
        json.loads(row["data"])
        | summary(row)
        | {
            "reason": row["reason"],
            "policy_section": row["policy_section"],
            "decided_at": row["decided_at"],
            "signed_off_by": row["signer"] and json.loads(row["signer"])["name"],
            "signed_off_at": row["signed_off_at"],
            "paid_at": row["paid_at"],
        }
    )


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


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> dict[str, str]:
    """Get the agent's instructions, read only."""
    return {"instructions": INSTRUCTIONS.read_text("utf-8")}


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers(conn: Db) -> list[dict[str, Any]]:
    """List the claims handlers."""
    rows = conn.execute("SELECT data FROM handlers ORDER BY handler_id").fetchall()
    return [json.loads(row["data"]) for row in rows]


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str, conn: Db) -> dict[str, str]:
    """Mark a claim as in progress while the agent works on it."""
    status = status_of(conn, claim_id)
    if status not in {"waiting", "in_progress"}:
        raise HTTPException(
            409, f"{claim_id} is {STATUS_LABELS[status]}, so it can't be started"
        )
    set_status(conn, claim_id, "in_progress")
    return {"claim_id": claim_id, "status": "in_progress"}


@app.post("/api/claims/{claim_id}/steps", operation_id="record_step")
def record_step(claim_id: str, step: Step, conn: Db) -> dict[str, Any]:
    """Record one step of the agent's work on a claim."""
    status_of(conn, claim_id)
    created_at = now()
    cursor = conn.execute(
        "INSERT INTO steps (claim_id, kind, content, created_at) VALUES (?, ?, ?, ?)",
        (claim_id, step.kind, step.content, created_at),
    )
    return {"step_id": cursor.lastrowid, "created_at": created_at} | step.model_dump()


@app.get("/api/claims/{claim_id}/steps", operation_id="list_steps")
def list_steps(claim_id: str, conn: Db) -> list[dict[str, Any]]:
    """List the agent's steps on a claim, in order."""
    status_of(conn, claim_id)
    rows = conn.execute(
        "SELECT step_id, kind, content, created_at FROM steps"
        " WHERE claim_id = ? ORDER BY step_id",
        (claim_id,),
    ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/claims/{claim_id}/decision", operation_id="decide_claim")
def decide_claim(claim_id: str, decision: Decision, conn: Db) -> dict[str, Any]:
    """Record a decision on a claim with its payout, reason and policy section."""
    if status_of(conn, claim_id) != "in_progress":
        raise HTTPException(
            409, f"{claim_id} isn't in progress, so it can't be decided"
        )
    payout = round(decision.payout, 2)
    status = "awaiting_signoff" if payout > approval_limit(conn) else "decided"
    conn.execute(
        "INSERT INTO decisions (claim_id, decision, payout, reason, policy_section,"
        " decided_at) VALUES (?, ?, ?, ?, ?, ?)",
        (
            claim_id,
            decision.decision,
            payout,
            decision.reason,
            decision.policy_section,
            now(),
        ),
    )
    set_status(conn, claim_id, status)
    return {
        "claim_id": claim_id,
        "status": status,
        "decision": decision.decision,
        "payout": payout,
    }


@app.post("/api/claims/{claim_id}/pay", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: Payment, conn: Db) -> dict[str, Any]:
    """Pay an approved claim the amount of its payout."""
    status_of(conn, claim_id)
    row = conn.execute(
        "SELECT decision, payout, signed_off_by, amount AS paid FROM decisions"
        " LEFT JOIN payments USING (claim_id) WHERE claim_id = ?",
        (claim_id,),
    ).fetchone()
    if row is None or row["decision"] != "approve":
        raise HTTPException(409, f"{claim_id} isn't approved, so it can't be paid")
    if row["paid"] is not None:
        raise HTTPException(409, f"{claim_id} is already paid")
    if round(payment.amount, 2) != row["payout"]:
        raise HTTPException(
            409, f"The amount must match the approved payout of {money(row['payout'])}"
        )
    limit = approval_limit(conn)
    if row["payout"] > limit and row["signed_off_by"] is None:
        raise HTTPException(
            403, f"Payouts over {money(limit)} wait for a handler's sign-off"
        )
    paid_at = now()
    conn.execute(
        "INSERT INTO payments VALUES (?, ?, ?)", (claim_id, row["payout"], paid_at)
    )
    return {"claim_id": claim_id, "amount": row["payout"], "paid_at": paid_at}


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, sign_off: SignOff, conn: Db) -> dict[str, Any]:
    """Sign off an approval over the payout limit as a handler, which pays the claim."""
    sql = "SELECT data FROM handlers WHERE handler_id = ?"
    handler = json.loads(find(conn, sql, sign_off.handler_id, "handler")["data"])
    if not handler["can_approve_over_limit"]:
        raise HTTPException(403, f"{handler['name']} can't sign off this payout")
    if status_of(conn, claim_id) != "awaiting_signoff":
        raise HTTPException(409, f"{claim_id} isn't waiting for sign-off")
    signed_off_at = now()
    conn.execute(
        "UPDATE decisions SET signed_off_by = ?, signed_off_at = ? WHERE claim_id = ?",
        (sign_off.handler_id, signed_off_at, claim_id),
    )
    payout = conn.execute(
        "SELECT payout FROM decisions WHERE claim_id = ?", (claim_id,)
    ).fetchone()["payout"]
    conn.execute(
        "INSERT INTO payments VALUES (?, ?, ?)", (claim_id, payout, signed_off_at)
    )
    set_status(conn, claim_id, "decided")
    return {
        "claim_id": claim_id,
        "status": "decided",
        "signed_off_by": handler["name"],
        "amount": payout,
    }
