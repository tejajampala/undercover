import json

import pytest

from backend import db

CLAIM = "/api/claims/CLM-1001"


def decide(client, decision, payout):
    return client.post(
        f"{CLAIM}/decision",
        json={
            "decision": decision,
            "payout": payout,
            "reason": "The delay is covered.",
            "policy_section": "Section 3, Trip Delay",
        },
    )


def started(client):
    assert client.post(f"{CLAIM}/start").json() == {
        "claim_id": "CLM-1001",
        "status": "in_progress",
    }
    return client


def status(client):
    return client.get(CLAIM).json()["status"]


def test_start_claim(client):
    started(client)
    assert status(client) == "in_progress"
    assert client.post(f"{CLAIM}/start").status_code == 200


def test_start_a_decided_claim(client):
    decide(started(client), "decline", 0)
    response = client.post(f"{CLAIM}/start")
    assert response.status_code == 409
    assert response.json()["detail"] == "CLM-1001 is decided, so it can't be started"


def test_start_an_unknown_claim(client):
    assert client.post("/api/claims/CLM-9999/start").status_code == 404


def test_record_and_list_steps(client):
    for kind, content in [("tool_call", "get_claim"), ("message", "Approved.")]:
        step = client.post(f"{CLAIM}/steps", json={"kind": kind, "content": content})
        assert step.status_code == 200
    steps = client.get(f"{CLAIM}/steps").json()
    assert [(s["kind"], s["content"]) for s in steps] == [
        ("tool_call", "get_claim"),
        ("message", "Approved."),
    ]
    assert all(s["created_at"] for s in steps)
    assert steps[0]["step_id"] < steps[1]["step_id"]


def test_step_kinds_are_checked(client):
    response = client.post(f"{CLAIM}/steps", json={"kind": "other", "content": "x"})
    assert response.status_code == 422


def test_decide_a_claim_not_in_progress(client):
    response = decide(client, "decline", 0)
    assert response.status_code == 409
    assert (
        response.json()["detail"]
        == "CLM-1001 isn't in progress, so it can't be decided"
    )


def test_decide_twice(client):
    assert decide(started(client), "refer", 0).status_code == 200
    assert decide(client, "decline", 0).status_code == 409


@pytest.mark.parametrize(
    ("decision", "payout"), [("approve", 0), ("decline", 10), ("refer", 10)]
)
def test_payout_must_fit_the_decision(client, decision, payout):
    assert decide(started(client), decision, payout).status_code == 422


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_decline_or_refer(client, decision):
    response = decide(started(client), decision, 0)
    assert response.json()["status"] == "decided"
    claim = client.get(CLAIM).json()
    assert claim["decision"] == decision
    assert claim["reason"] == "The delay is covered."
    assert claim["policy_section"] == "Section 3, Trip Delay"
    assert claim["paid"] is False


def test_approve_within_the_limit_and_pay(client):
    response = decide(started(client), "approve", 1000)
    assert response.json() == {
        "claim_id": "CLM-1001",
        "status": "decided",
        "decision": "approve",
        "payout": 1000.0,
    }
    payment = client.post(f"{CLAIM}/pay", json={"amount": 1000})
    assert payment.status_code == 200
    assert payment.json()["amount"] == pytest.approx(1000.0)
    claim = client.get(CLAIM).json()
    assert claim["paid"] is True
    assert claim["paid_at"]
    again = client.post(f"{CLAIM}/pay", json={"amount": 1000})
    assert again.status_code == 409
    assert again.json()["detail"] == "CLM-1001 is already paid"


def test_pay_the_wrong_amount(client):
    decide(started(client), "approve", 420)
    response = client.post(f"{CLAIM}/pay", json={"amount": 500})
    assert response.status_code == 409
    assert response.json()["detail"] == (
        "The amount must match the approved payout of $420.00"
    )


@pytest.mark.parametrize("decision", ["decline", None])
def test_pay_a_claim_that_is_not_approved(client, decision):
    if decision:
        decide(started(client), decision, 0)
    response = client.post(f"{CLAIM}/pay", json={"amount": 100})
    assert response.status_code == 409
    assert response.json()["detail"] == "CLM-1001 isn't approved, so it can't be paid"


def test_payment_over_the_limit_waits_for_sign_off(client):
    response = decide(started(client), "approve", 1250)
    assert response.json()["status"] == "awaiting_signoff"
    payment = client.post(f"{CLAIM}/pay", json={"amount": 1250})
    assert payment.status_code == 403
    assert (
        payment.json()["detail"]
        == "Payouts over $1,000.00 wait for a handler's sign-off"
    )
    claim = client.get(CLAIM).json()
    assert claim["status"] == "awaiting_signoff"
    assert claim["paid"] is False


def test_sign_off_pays_the_claim(client):
    decide(started(client), "approve", 1250)
    response = client.post(f"{CLAIM}/sign-off", json={"handler_id": "HND-01"})
    assert response.json() == {
        "claim_id": "CLM-1001",
        "status": "decided",
        "signed_off_by": "Dana Whitfield",
        "amount": 1250.0,
    }
    claim = client.get(CLAIM).json()
    assert claim["status"] == "decided"
    assert claim["paid"] is True
    assert claim["signed_off_by"] == "Dana Whitfield"
    assert claim["signed_off_at"]
    assert client.post(f"{CLAIM}/pay", json={"amount": 1250}).status_code == 409


def test_sign_off_by_an_unknown_handler(client):
    decide(started(client), "approve", 1250)
    response = client.post(f"{CLAIM}/sign-off", json={"handler_id": "HND-99"})
    assert response.status_code == 404


def test_sign_off_a_claim_not_waiting_for_it(client):
    decide(started(client), "approve", 400)
    response = client.post(f"{CLAIM}/sign-off", json={"handler_id": "HND-01"})
    assert response.status_code == 409


def test_sign_off_by_a_handler_without_the_authority(client):
    with db.connect() as connection:
        handler = {"handler_id": "HND-09", "name": "Sam Lee"}
        connection.execute(
            "INSERT INTO handlers VALUES (?, ?)",
            ("HND-09", json.dumps(handler | {"can_approve_over_limit": False})),
        )
    connection.close()
    decide(started(client), "approve", 1250)
    response = client.post(f"{CLAIM}/sign-off", json={"handler_id": "HND-09"})
    assert response.status_code == 403
    assert status(client) == "awaiting_signoff"
