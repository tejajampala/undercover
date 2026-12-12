import pytest

from backend import db


def test_seeding_reads_only_the_files_directly_in_data(monkeypatch):
    names = []
    real_load = db.load

    def spy(name):
        names.append(name)
        return real_load(name)

    monkeypatch.setattr(db, "load", spy)
    db.reset()
    assert names
    assert all("/" not in name and "\\" not in name for name in names)
    assert all((db.DATA / name).parent == db.DATA for name in names)


def test_reset_restores_the_queue(client):
    with db.connect() as connection:
        connection.execute("UPDATE claims SET status = 'decided'")
    connection.close()
    db.reset()
    assert client.get("/api/claims/CLM-1001").json()["status"] == "waiting"


def test_list_claims(client):
    claims = client.get("/api/claims").json()
    assert [c["claim_id"] for c in claims] == [f"CLM-{n}" for n in range(1001, 1026)]
    assert {c["status"] for c in claims} == {"waiting"}
    first = claims[0]
    assert first["customer_name"] == "Maya Patel"
    assert first["claim_type"] == "trip_delay"
    assert first["amount_claimed"] == pytest.approx(420.0)
    assert first["decision"] is None
    assert first["payout"] is None
    assert first["paid"] is False


def test_get_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "waiting"
    assert claim["story"].startswith("My flight home from Rome")
    assert len(claim["items"]) == 3
    assert len(claim["documents"]) == 4
    assert claim["decision"] is None


def test_unknown_claim(client):
    response = client.get("/api/claims/CLM-9999")
    assert response.status_code == 404
    assert response.json() == {"detail": "No claim CLM-9999"}


def test_get_policy(client):
    policy = client.get("/api/policies/POL-2001").json()
    assert policy["plan"] == "premium"
    assert policy["plan_details"]["trip_delay_max"] == pytest.approx(800.0)
    assert policy["plan_details"]["deductible_applies_to"] == [
        "baggage",
        "emergency_medical",
    ]
    assert policy["add_on_details"] == []


def test_get_policy_with_add_ons(client):
    policies = db.load("policies.json")
    with_add_on = next(p for p in policies if p["add_ons"])
    policy = client.get(f"/api/policies/{with_add_on['policy_id']}").json()
    assert [a["add_on"] for a in policy["add_on_details"]] == with_add_on["add_ons"]


def test_unknown_policy(client):
    assert client.get("/api/policies/POL-9999").status_code == 404


def test_get_customer(client):
    customer = client.get("/api/customers/CUS-3001").json()
    assert customer["name"] == "Maya Patel"
    assert [c["claim_id"] for c in customer["previous_claims"]] == ["CLM-0412"]


def test_unknown_customer(client):
    assert client.get("/api/customers/CUS-9999").status_code == 404


def test_get_policy_wording(client):
    wording = client.get("/api/policy-wording").json()["policy_wording"]
    assert wording == (db.DATA / "policy_wording.md").read_text("utf-8")


def test_list_handlers(client):
    handlers = client.get("/api/handlers").json()
    assert [h["name"] for h in handlers] == [
        "Dana Whitfield",
        "Marcus Oyelaran",
        "Priya Raman",
    ]


def test_get_instructions(client):
    instructions = client.get("/api/instructions").json()["instructions"]
    assert instructions.startswith("# The UnderCover Agent")
    assert "decide_claim" in instructions
