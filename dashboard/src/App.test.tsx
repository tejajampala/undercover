import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";
import { parseRoute } from "./route";
import { CLAIM, CUSTOMER, POLICY, SUMMARY, stubApi } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.location.hash = "";
});

function go(hash: string) {
  act(() => {
    window.location.hash = hash;
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
}

it("parses routes", () => {
  expect(parseRoute("")).toEqual({ page: "queue" });
  expect(parseRoute("#/")).toEqual({ page: "queue" });
  expect(parseRoute("#/instructions")).toEqual({ page: "instructions" });
  expect(parseRoute("#/claims/CLM-1001")).toEqual({
    page: "claim",
    claimId: "CLM-1001",
  });
  expect(parseRoute("#/claims/")).toEqual({ page: "queue" });
});

it("moves between the pages", async () => {
  stubApi({
    "/api/claims": [SUMMARY],
    "/api/instructions": { instructions: "Decide claims." },
    "/api/claims/CLM-1001": CLAIM,
    "/api/claims/CLM-1001/steps": [],
    "/api/policies/POL-2001": POLICY,
    "/api/customers/CUS-3001": CUSTOMER,
  });
  render(<App />);
  expect(
    await screen.findByRole("heading", { name: "Claims queue" }),
  ).toBeDefined();
  expect(screen.getByRole("link", { name: "Queue" }).ariaCurrent).toBe("page");

  go("#/instructions");
  expect(await screen.findByText("Decide claims.")).toBeDefined();
  expect(
    screen.getByRole("link", { name: "Agent instructions" }).ariaCurrent,
  ).toBe("page");

  go("#/claims/CLM-1001");
  expect(await screen.findByText("Flight home canceled")).toBeDefined();
});
