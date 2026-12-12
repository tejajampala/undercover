import { usePoll } from "./api";
import { Offline } from "./Badges";

export function Instructions() {
  const { data, failed } = usePoll<{ instructions: string }>(
    "/api/instructions",
  );

  return (
    <>
      <h1>Agent instructions</h1>
      <p className="note">
        The instructions the UnderCover Agent works from. Read only.
      </p>
      {failed && <Offline />}
      {data && (
        <section className="panel">
          <pre className="instructions">{data.instructions}</pre>
        </section>
      )}
    </>
  );
}
