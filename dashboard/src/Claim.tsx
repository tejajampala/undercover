import {
  type Claim as ClaimRecord,
  type Customer,
  type Policy,
  usePoll,
} from "./api";
import { Offline, StatusBadge } from "./Badges";
import { Decision } from "./Decision";
import { money, words } from "./format";
import { Steps } from "./Steps";

function ClaimDetails({ claim }: Readonly<{ claim: ClaimRecord }>) {
  return (
    <section className="panel" aria-labelledby="claim-heading">
      <h2 id="claim-heading">The claim</h2>
      <dl className="facts">
        <dt>Incident</dt>
        <dd>
          <span className="mono">{claim.incident_date}</span>,{" "}
          {claim.incident_location}
        </dd>
        <dt>Submitted</dt>
        <dd className="mono">{claim.submitted_on}</dd>
      </dl>
      <h3>The customer&apos;s story</h3>
      <p className="story">{claim.story}</p>
      <h3>Items claimed</h3>
      <table>
        <tbody>
          {claim.items.map((item) => (
            <tr key={item.description}>
              <td>{item.description}</td>
              <td>{words(item.category)}</td>
              <td className="number mono">{money(item.amount)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row" colSpan={2}>
              Total claimed
            </th>
            <td className="number mono">{money(claim.amount_claimed)}</td>
          </tr>
        </tfoot>
      </table>
      <h3>Documents</h3>
      {claim.documents.map((document) => (
        <details key={document.name} className="document">
          <summary>{document.name}</summary>
          <p>{document.content}</p>
        </details>
      ))}
    </section>
  );
}

function PolicyDetails({ policy }: Readonly<{ policy: Policy }>) {
  return (
    <section className="panel" aria-labelledby="policy-heading">
      <h2 id="policy-heading">
        Policy <span className="mono">{policy.policy_id}</span>
      </h2>
      <dl className="facts">
        <dt>Plan</dt>
        <dd>{policy.plan_details.name}</dd>
        <dt>Add-ons</dt>
        <dd>{policy.add_on_details.map((a) => a.name).join(", ") || "None"}</dd>
        <dt>Trip</dt>
        <dd>
          {policy.trip.destination},{" "}
          <span className="mono">
            {policy.trip.departs_on} to {policy.trip.returns_on}
          </span>
        </dd>
        <dt>Trip cost</dt>
        <dd className="mono">{money(policy.trip.trip_cost)}</dd>
        <dt>Travelers</dt>
        <dd>{policy.travelers.join(", ")}</dd>
        <dt>Bought</dt>
        <dd className="mono">{policy.purchased_on}</dd>
      </dl>
    </section>
  );
}

function CustomerHistory({ customer }: Readonly<{ customer: Customer }>) {
  return (
    <section className="panel" aria-labelledby="history-heading">
      <h2 id="history-heading">Earlier claims</h2>
      <p className="note">
        {customer.name}, a customer since{" "}
        <span className="mono">{customer.customer_since}</span>
      </p>
      {customer.previous_claims.length === 0 ? (
        <p>No earlier claims.</p>
      ) : (
        <ul className="history">
          {customer.previous_claims.map((earlier) => (
            <li key={earlier.claim_id}>
              <span className="mono">{earlier.filed_on}</span> {earlier.summary}
              : {earlier.outcome},{" "}
              <span className="mono">{money(earlier.amount_paid)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function Claim({ claimId }: Readonly<{ claimId: string }>) {
  const {
    data: claim,
    failed,
    reload,
  } = usePoll<ClaimRecord>(`/api/claims/${claimId}`);
  const { data: policy } = usePoll<Policy>(
    claim ? `/api/policies/${claim.policy_id}` : null,
  );
  const { data: customer } = usePoll<Customer>(
    claim ? `/api/customers/${claim.customer_id}` : null,
  );

  return (
    <>
      <a href="#/" className="back">
        Back to the queue
      </a>
      {failed && <Offline />}
      {claim && (
        <>
          <div className="title">
            <h1>
              <span className="mono">{claim.claim_id}</span> {claim.summary}
            </h1>
            <StatusBadge status={claim.status} />
          </div>
          <p className="note">
            {words(claim.claim_type)} claim from {claim.customer_name}
          </p>
          <div className="columns">
            <div className="stack">
              <Decision claim={claim} onSignedOff={reload} />
              <ClaimDetails claim={claim} />
            </div>
            <div className="stack">
              <Steps claimId={claim.claim_id} />
              {policy && <PolicyDetails policy={policy} />}
              {customer && <CustomerHistory customer={customer} />}
            </div>
          </div>
        </>
      )}
    </>
  );
}
