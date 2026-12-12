"""Work the claims queue.

`uv run -m agent` works every waiting claim in queue order, and
`uv run -m agent CLM-1001` works one claim.
"""

import sys
import uuid

from agent import main as agent


def waiting_claims() -> list[str]:
    """Return the ids of the waiting claims, in queue order."""
    with agent.backend() as client:
        claims = client.get("/api/claims").raise_for_status().json()
    return [claim["claim_id"] for claim in claims if claim["status"] == "waiting"]


def outcome(claim_id: str) -> str:
    """Describe where a claim stands after the agent has worked on it."""
    with agent.backend() as client:
        claim = client.get(f"/api/claims/{claim_id}").raise_for_status().json()
    if claim["decision"] is None:
        return f"{claim_id}  no decision  ({claim['status']})"
    return (
        f"{claim_id}  {claim['decision']}  ${claim['payout']:,.2f}  ({claim['status']})"
    )


def main(claim_ids: list[str]) -> None:
    for claim_id in claim_ids or waiting_claims():
        agent.run(claim_id, str(uuid.uuid4()))
        print(outcome(claim_id))


if __name__ == "__main__":
    main(sys.argv[1:])
