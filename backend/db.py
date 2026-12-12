"""The UnderCover database: SQLite, seeded from the business data in data/."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
DEFAULT_DB = Path(__file__).resolve().parent / "undercover.db"

SCHEMA = """
CREATE TABLE company (data TEXT NOT NULL);
CREATE TABLE plans (plan TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE add_ons (add_on TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE handlers (handler_id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE customers (customer_id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE policies (policy_id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE claims (
    claim_id TEXT PRIMARY KEY,
    position INTEGER NOT NULL,
    customer_id TEXT NOT NULL REFERENCES customers,
    status TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE decisions (
    claim_id TEXT PRIMARY KEY REFERENCES claims,
    decision TEXT NOT NULL,
    payout REAL NOT NULL,
    reason TEXT NOT NULL,
    policy_section TEXT NOT NULL,
    decided_at TEXT NOT NULL,
    signed_off_by TEXT REFERENCES handlers,
    signed_off_at TEXT
);
CREATE TABLE payments (
    claim_id TEXT PRIMARY KEY REFERENCES claims,
    amount REAL NOT NULL,
    paid_at TEXT NOT NULL
);
CREATE TABLE steps (
    step_id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claims,
    kind TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def path() -> Path:
    """Return the database file: UNDERCOVER_DB if set, else backend/undercover.db."""
    return Path(os.getenv("UNDERCOVER_DB", str(DEFAULT_DB)))


def connect() -> sqlite3.Connection:
    """Open a connection that returns rows by column name."""
    connection = sqlite3.connect(path(), check_same_thread=False)
    connection.row_factory = sqlite3.Row
    return connection


def load(name: str):
    """Read one of the JSON files directly in data/."""
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def seed(connection: sqlite3.Connection) -> None:
    """Create the tables and fill them from data/, never the evaluation set."""
    connection.executescript(SCHEMA)
    connection.execute(
        "INSERT INTO company VALUES (?)", (json.dumps(load("company.json")),)
    )
    plans = load("plans.json")
    connection.executemany(
        "INSERT INTO plans VALUES (?, ?)",
        [
            (
                plan["plan"],
                json.dumps(
                    plan | {"deductible_applies_to": plans["deductible_applies_to"]}
                ),
            )
            for plan in plans["plans"]
        ],
    )
    connection.executemany(
        "INSERT INTO add_ons VALUES (?, ?)",
        [(add_on["add_on"], json.dumps(add_on)) for add_on in plans["add_ons"]],
    )
    connection.executemany(
        "INSERT INTO handlers VALUES (?, ?)",
        [(h["handler_id"], json.dumps(h)) for h in load("handlers.json")],
    )
    connection.executemany(
        "INSERT INTO customers VALUES (?, ?)",
        [(c["customer_id"], json.dumps(c)) for c in load("customers.json")],
    )
    connection.executemany(
        "INSERT INTO policies VALUES (?, ?)",
        [(p["policy_id"], json.dumps(p)) for p in load("policies.json")],
    )
    claims = load("claims.json")
    connection.executemany(
        "INSERT INTO claims VALUES (?, ?, ?, 'waiting', ?)",
        [
            (
                claim["claim_id"],
                position,
                claim["customer_id"],
                json.dumps({k: v for k, v in claim.items() if k != "status"}),
            )
            for position, claim in enumerate(claims)
        ],
    )


def init() -> None:
    """Create and seed the database if it is new."""
    with closing(connect()) as connection, connection:
        new = not connection.execute(
            "SELECT 1 FROM sqlite_master WHERE name = 'claims'"
        ).fetchone()
        if new:
            seed(connection)


def reset() -> None:
    """Delete the database and seed it again from data/."""
    path().unlink(missing_ok=True)
    path().parent.mkdir(parents=True, exist_ok=True)
    init()
