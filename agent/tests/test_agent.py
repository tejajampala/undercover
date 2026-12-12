from pathlib import Path

from langchain_core.messages import AIMessage

from agent import main

from .conftest import StubModel

DECISION = {
    "claim_id": "CLM-1001",
    "decision": "approve",
    "reason": "The flight was canceled for a crew problem, a covered cause.",
    "policy_section": "Section 3, Trip Delay",
}


def tool_call(name, call_id, **args):
    return {"name": name, "args": args, "id": call_id}


def stub(*replies):
    return StubModel(messages=iter(replies))


def approve_and_pay(payout):
    return stub(
        AIMessage(
            content="", tool_calls=[tool_call("get_claim", "1", claim_id="CLM-1001")]
        ),
        AIMessage(
            content="Reading the policy, history and wording.",
            tool_calls=[
                tool_call("get_policy", "2", policy_id="POL-2001"),
                tool_call("get_customer", "3", customer_id="CUS-3001"),
                tool_call("get_policy_wording", "4"),
            ],
        ),
        AIMessage(
            content="",
            tool_calls=[tool_call("decide_claim", "5", **DECISION, payout=payout)],
        ),
        AIMessage(
            content="",
            tool_calls=[
                tool_call("pay_claim", "6", claim_id="CLM-1001", amount=payout)
            ],
        ),
        AIMessage(content=f"Approved, ${payout:,.2f}."),
    )


def test_run_decides_and_pays_a_claim(client):
    assert (
        main.run("CLM-1001", "thread-1", approve_and_pay(420.0)) == "Approved, $420.00."
    )
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["decision"] == "approve"
    assert claim["payout"] == 420.0
    assert claim["paid"] is True
    assert claim["policy_section"] == "Section 3, Trip Delay"
    steps = client.get("/api/claims/CLM-1001/steps").json()
    assert [s["kind"] for s in steps] == [
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_call",
        "tool_call",
        "message",
        "tool_result",
        "tool_result",
        "tool_result",
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_result",
        "message",
    ]
    assert steps[0]["content"] == 'get_claim {"claim_id": "CLM-1001"}'
    assert steps[1]["content"].startswith("get_claim: {")
    assert "My flight home from Rome" in steps[1]["content"]
    assert steps[-1]["content"] == "Approved, $420.00."


def test_payment_over_the_limit_waits_for_sign_off(client):
    main.run("CLM-1001", "thread-1", approve_and_pay(1250.0))
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "awaiting_signoff"
    assert claim["paid"] is False
    steps = client.get("/api/claims/CLM-1001/steps").json()
    assert steps[-2]["content"] == (
        'pay_claim: {"detail":"Payouts over $1,000.00 wait for a handler\'s sign-off"}'
    )


def test_run_takes_its_instructions_from_the_backend(monkeypatch):
    prompts = []
    real_create_agent = main.create_agent

    def spy(model, tools, system_prompt):
        prompts.append(system_prompt)
        return real_create_agent(model, tools=tools, system_prompt=system_prompt)

    monkeypatch.setattr(main, "create_agent", spy)
    main.run("CLM-1001", "thread-1", stub(AIMessage(content="Referred.")))
    instructions = Path("backend/instructions.md").read_text("utf-8")
    assert prompts == [instructions]


def test_tools_return_errors_as_text():
    reply = main.decide_claim.invoke(DECISION | {"payout": 100.0})
    assert reply == '{"detail":"CLM-1001 isn\'t in progress, so it can\'t be decided"}'


def test_nothing_in_the_product_reads_the_answer_key():
    for folder in ("agent", "backend"):
        for path in Path(folder).rglob("*.py"):
            if "tests" not in path.parts:
                assert "evals" not in path.read_text("utf-8"), path


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"


def test_steps_keep_text_readable():
    message = AIMessage(
        content="",
        tool_calls=[tool_call("decide_claim", "1", reason="The plan’s limit")],
    )
    assert main.steps(message) == [
        {"kind": "tool_call", "content": 'decide_claim {"reason": "The plan’s limit"}'}
    ]
