import { useState } from "react";
import { type Claim, type Handler, postJson, usePoll } from "./api";
import { DecisionBadge } from "./Badges";
import { money } from "./format";

function payment(claim: Claim): string {
  if (claim.paid && claim.payout !== null && claim.paid_at) {
    return `Paid ${money(claim.payout)} on ${claim.paid_at.slice(0, 10)}`;
  }
  if (claim.status === "awaiting_signoff") {
    return "The payment waits for a handler's sign-off";
  }
  return "Not paid";
}

function SignOff({
  claim,
  onSignedOff,
}: Readonly<{ claim: Claim; onSignedOff: () => void }>) {
  const { data: handlers } = usePoll<Handler[]>("/api/handlers");
  const [handlerId, setHandlerId] = useState("");
  const [error, setError] = useState("");

  const signOff = () => {
    postJson(`/api/claims/${claim.claim_id}/sign-off`, {
      handler_id: handlerId,
    }).then(onSignedOff, (reason: unknown) => {
      setError(reason instanceof Error ? reason.message : String(reason));
    });
  };

  return (
    <div className="sign-off">
      <h3>Sign-off</h3>
      <p>
        The payout is over the $1,000.00 approval limit, so a handler signs it
        off before it is paid.
      </p>
      <label>
        Handler{" "}
        <select
          value={handlerId}
          onChange={(event) => {
            setHandlerId(event.target.value);
          }}
        >
          <option value="">Choose a handler</option>
          {handlers
            ?.filter((h) => h.can_approve_over_limit)
            .map((h) => (
              <option key={h.handler_id} value={h.handler_id}>
                {h.name}
              </option>
            ))}
        </select>
      </label>
      <button type="button" disabled={!handlerId} onClick={signOff}>
        Sign off and pay {money(claim.payout ?? 0)}
      </button>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

export function Decision({
  claim,
  onSignedOff,
}: Readonly<{ claim: Claim; onSignedOff: () => void }>) {
  return (
    <section className="panel" aria-labelledby="decision-heading">
      <h2 id="decision-heading">The agent&apos;s decision</h2>
      {claim.decision === null ? (
        <p className="note">
          {claim.status === "in_progress"
            ? "The agent is working on this claim."
            : "The agent hasn't worked on this claim yet."}
        </p>
      ) : (
        <>
          <div className="verdict">
            <DecisionBadge decision={claim.decision} />
            <span className="payout mono">{money(claim.payout ?? 0)}</span>
          </div>
          <p className="reason">{claim.reason}</p>
          <dl className="facts">
            <dt>Policy</dt>
            <dd>{claim.policy_section}</dd>
            {claim.decision === "approve" && (
              <>
                <dt>Payment</dt>
                <dd>{payment(claim)}</dd>
              </>
            )}
            {claim.signed_off_by && (
              <>
                <dt>Signed off</dt>
                <dd>{claim.signed_off_by}</dd>
              </>
            )}
          </dl>
          {claim.status === "awaiting_signoff" && (
            <SignOff claim={claim} onSignedOff={onSignedOff} />
          )}
        </>
      )}
    </section>
  );
}
