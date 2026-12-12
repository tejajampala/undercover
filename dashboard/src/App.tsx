import { Claim } from "./Claim";
import { Instructions } from "./Instructions";
import { Queue } from "./Queue";
import { useRoute } from "./route";

export function App() {
  const route = useRoute();

  return (
    <div className="app">
      <header className="header">
        <a className="brand" href="#/">
          UnderCover <span className="tagline">Claims desk</span>
        </a>
        <nav aria-label="Main">
          <a
            href="#/"
            aria-current={route.page === "queue" ? "page" : undefined}
          >
            Queue
          </a>
          <a
            href="#/instructions"
            aria-current={route.page === "instructions" ? "page" : undefined}
          >
            Agent instructions
          </a>
        </nav>
      </header>
      <main>
        {route.page === "queue" && <Queue />}
        {route.page === "instructions" && <Instructions />}
        {route.page === "claim" && (
          <Claim key={route.claimId} claimId={route.claimId} />
        )}
      </main>
    </div>
  );
}
