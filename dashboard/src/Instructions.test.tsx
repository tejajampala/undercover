import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Instructions } from "./Instructions";
import { stubApi } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("shows the agent's instructions, read only", async () => {
  stubApi({
    "/api/instructions": { instructions: "# The UnderCover Agent\n\nDecide." },
  });
  render(<Instructions />);
  const text = await screen.findByText(/# The UnderCover Agent/);
  expect(text.textContent).toBe("# The UnderCover Agent\n\nDecide.");
  expect(screen.getByText(/Read only/)).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("button")).toBeNull();
});
