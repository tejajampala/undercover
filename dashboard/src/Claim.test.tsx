import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Claim } from "./Claim";
import { CLAIM, CUSTOMER, POLICY, type Routes, stubApi } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function routes(overrides: Routes = {}): Routes {
  return {
    "/api/claims/CLM-1001": CLAIM,
    "/api/claims/CLM-1001/steps": [],
    "/api/policies/POL-2001": POLICY,
    "/api/customers/CUS-3001": CUSTOMER,
    "/api/handlers": [],
    ...overrides,
  };
}

it("shows the claim in full", async () => {
  stubApi(routes());
  render(<Claim claimId="CLM-1001" />);
  expect(await screen.findByText("Flight home canceled")).toBeDefined();
  expect(screen.getByText("Waiting")).toBeDefined();
  expect(screen.getByText("Trip delay claim from Maya Patel")).toBeDefined();
  expect(
    screen.getByText("My flight home from Rome was canceled."),
  ).toBeDefined();
  expect(screen.getByText("Airport hotel")).toBeDefined();
  expect(screen.getByText("Hotel receipt")).toBeDefined();
  expect(screen.getByText("Paid $420.00.")).toBeDefined();
});

it("shows the policy and the customer's earlier claims", async () => {
  stubApi(routes());
  render(<Claim claimId="CLM-1001" />);
  expect(await screen.findByText("UnderCover Premium")).toBeDefined();
  expect(screen.getByText("None")).toBeDefined();
  expect(screen.getByText("$3,100.00")).toBeDefined();
  expect(
    await screen.findByText(/Checked bag arrived 30 hours late/),
  ).toBeDefined();
});

it("lists add-ons, and says when there are no earlier claims", async () => {
  stubApi(
    routes({
      "/api/policies/POL-2001": {
        ...POLICY,
        add_on_details: [
          { add_on: "electronics_plus", name: "Electronics Plus", effect: "" },
        ],
      },
      "/api/customers/CUS-3001": { ...CUSTOMER, previous_claims: [] },
    }),
  );
  render(<Claim claimId="CLM-1001" />);
  expect(await screen.findByText("Electronics Plus")).toBeDefined();
  expect(await screen.findByText("No earlier claims.")).toBeDefined();
});

it("says when the backend is down", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  render(<Claim claimId="CLM-1001" />);
  expect(await screen.findByRole("alert")).toBeDefined();
});
