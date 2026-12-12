import type { DecisionKind, Status } from "./api";
import { DECISION_LABELS, STATUS_LABELS } from "./format";

export function StatusBadge({ status }: Readonly<{ status: Status }>) {
  return (
    <span className={`badge status-${status}`}>{STATUS_LABELS[status]}</span>
  );
}

export function DecisionBadge({
  decision,
}: Readonly<{ decision: DecisionKind }>) {
  return (
    <span className={`badge decision-${decision}`}>
      {DECISION_LABELS[decision]}
    </span>
  );
}

export function Offline() {
  return (
    <p className="alert" role="alert">
      The backend isn&apos;t responding. Start it with npm run dev.
    </p>
  );
}
