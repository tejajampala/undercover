from agent import __main__ as cli
from agent import main


def fake_run(client, worked):
    def run(claim_id, thread_id):
        worked.append(claim_id)
        client.post(f"/api/claims/{claim_id}/start")
        client.post(
            f"/api/claims/{claim_id}/decision",
            json={
                "decision": "approve",
                "payout": 420,
                "reason": "Covered.",
                "policy_section": "Section 3, Trip Delay",
            },
        )
        return "Approved."

    return run


def test_one_claim(client, monkeypatch, capsys):
    worked = []
    monkeypatch.setattr(main, "run", fake_run(client, worked))
    cli.main(["CLM-1001"])
    assert worked == ["CLM-1001"]
    assert capsys.readouterr().out == "CLM-1001  approve  $420.00  (decided)\n"


def test_every_waiting_claim_in_queue_order(client, monkeypatch):
    client.post("/api/claims/CLM-1002/start")
    client.post(
        "/api/claims/CLM-1002/decision",
        json={"decision": "refer", "payout": 0, "reason": "x", "policy_section": "x"},
    )
    worked = []
    monkeypatch.setattr(main, "run", fake_run(client, worked))
    cli.main([])
    expected = [f"CLM-{n}" for n in range(1001, 1026) if n != 1002]
    assert worked == expected


def test_a_claim_with_no_decision(client, monkeypatch, capsys):
    monkeypatch.setattr(main, "run", lambda claim_id, thread_id: "")
    cli.main(["CLM-1003"])
    assert capsys.readouterr().out == "CLM-1003  no decision  (waiting)\n"
