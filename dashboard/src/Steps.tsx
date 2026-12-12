import { type Step, usePoll } from "./api";

const LONG = 240;

const KIND_LABELS: Record<Step["kind"], string> = {
  tool_call: "Tool call",
  tool_result: "Result",
  message: "Message",
};

function split(content: string, separator: string): [string, string] {
  const at = content.indexOf(separator);
  return at === -1
    ? [content, ""]
    : [content.slice(0, at), content.slice(at + separator.length)];
}

function StepBody({ step }: Readonly<{ step: Step }>) {
  if (step.kind === "message") return <p>{step.content}</p>;
  const [name, detail] = split(
    step.content,
    step.kind === "tool_call" ? " " : ": ",
  );
  if (detail.length <= LONG) {
    return (
      <p>
        <strong className="mono">{name}</strong>{" "}
        <span className="mono detail">{detail}</span>
      </p>
    );
  }
  return (
    <details>
      <summary>
        <strong className="mono">{name}</strong>{" "}
        <span className="mono detail">{detail.slice(0, LONG)}…</span>
      </summary>
      <pre className="detail">{detail}</pre>
    </details>
  );
}

export function Steps({ claimId }: Readonly<{ claimId: string }>) {
  const { data: steps } = usePoll<Step[]>(`/api/claims/${claimId}/steps`);

  return (
    <section className="panel" aria-labelledby="steps-heading">
      <h2 id="steps-heading">What the agent did</h2>
      {steps?.length === 0 && (
        <p className="note">
          No steps yet. The agent&apos;s steps appear here as it works.
        </p>
      )}
      <ol className="steps">
        {steps?.map((step) => (
          <li key={step.step_id} className={`step step-${step.kind}`}>
            <div className="step-head">
              <span className="kind">{KIND_LABELS[step.kind]}</span>
              <time className="mono" dateTime={step.created_at}>
                {step.created_at.slice(11, 19)}
              </time>
            </div>
            <StepBody step={step} />
          </li>
        ))}
      </ol>
    </section>
  );
}
