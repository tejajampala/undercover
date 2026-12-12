import { type ClaimSummary, type Status, usePoll } from "./api";
import { DecisionBadge, Offline, StatusBadge } from "./Badges";
import { STATUS_LABELS, money, words } from "./format";

const STATUSES: Status[] = [
  "waiting",
  "in_progress",
  "awaiting_signoff",
  "decided",
];

export function Queue() {
  const { data: claims, failed } = usePoll<ClaimSummary[]>("/api/claims");

  return (
    <>
      <h1>Claims queue</h1>
      {failed && <Offline />}
      {claims && (
        <>
          <ul className="counts" aria-label="Claims by status">
            {STATUSES.map((status) => (
              <li key={status} className={`count status-${status}`}>
                <span className="number">
                  {claims.filter((c) => c.status === status).length}
                </span>
                {STATUS_LABELS[status]}
              </li>
            ))}
          </ul>
          <section className="panel">
            <table>
              <thead>
                <tr>
                  <th scope="col">Claim</th>
                  <th scope="col">Customer</th>
                  <th scope="col">Type</th>
                  <th scope="col">Summary</th>
                  <th scope="col" className="number">
                    Claimed
                  </th>
                  <th scope="col">Submitted</th>
                  <th scope="col">Status</th>
                  <th scope="col">Decision</th>
                  <th scope="col" className="number">
                    Payout
                  </th>
                </tr>
              </thead>
              <tbody>
                {claims.map((claim) => (
                  <tr key={claim.claim_id}>
                    <td>
                      <a className="mono" href={`#/claims/${claim.claim_id}`}>
                        {claim.claim_id}
                      </a>
                    </td>
                    <td>{claim.customer_name}</td>
                    <td>{words(claim.claim_type)}</td>
                    <td className="summary">{claim.summary}</td>
                    <td className="number mono">
                      {money(claim.amount_claimed)}
                    </td>
                    <td className="mono">{claim.submitted_on}</td>
                    <td>
                      <StatusBadge status={claim.status} />
                    </td>
                    <td>
                      {claim.decision && (
                        <DecisionBadge decision={claim.decision} />
                      )}
                    </td>
                    <td className="number mono">
                      {claim.payout === null ? "" : money(claim.payout)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </>
  );
}
