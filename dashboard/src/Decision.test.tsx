import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { Claim, Handler } from "./api";
import { Decision } from "./Decision";
import { CLAIM, stubApi } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const HANDLERS: Handler[] = [
  {
    handler_id: "HND-01",
    name: "Dana Whitfield",
    role: "Senior Claims Handler",
    can_approve_over_limit: true,
  },
  {
    handler_id: "HND-09",
    name: "Sam Lee",
    role: "Trainee",
    can_approve_over_limit: false,
  },
];

const APPROVED: Claim = {
  ...CLAIM,
  status: "decided",
  decision: "approve",
  payout: 420,
  reason: "The flight was canceled for a crew problem.",
  policy_section: "Section 3, Trip Delay",
  decided_at: "2026-12-12T10:00:00+00:00",
  paid: true,
  paid_at: "2026-12-12T10:00:05+00:00",
};

const AWAITING: Claim = {
  ...APPROVED,
  status: "awaiting_signoff",
  payout: 1250,
  paid: false,
  paid_at: null,
};

function show(claim: Claim, onSignedOff = vi.fn()) {
  render(<Decision claim={claim} onSignedOff={onSignedOff} />);
  return onSignedOff;
}

it("says when the agent hasn't decided", () => {
  stubApi({});
  show(CLAIM);
  expect(
    screen.getByText("The agent hasn't worked on this claim yet."),
  ).toBeDefined();
  show({ ...CLAIM, status: "in_progress" });
  expect(screen.getByText("The agent is working on this claim.")).toBeDefined();
});

it("shows an approval with its reason, section and payment", () => {
  stubApi({});
  show(APPROVED);
  expect(screen.getByText("Approved")).toBeDefined();
  expect(screen.getByText("$420.00")).toBeDefined();
  expect(
    screen.getByText("The flight was canceled for a crew problem."),
  ).toBeDefined();
  expect(screen.getByText("Section 3, Trip Delay")).toBeDefined();
  expect(screen.getByText("Paid $420.00 on 2026-12-12")).toBeDefined();
  expect(screen.queryByRole("button")).toBeNull();
});

it("shows an approval that isn't paid yet", () => {
  stubApi({});
  show({ ...APPROVED, paid: false, paid_at: null });
  expect(screen.getByText("Not paid")).toBeDefined();
});

it("shows a decline with no payment and no sign-off", () => {
  stubApi({});
  show({ ...APPROVED, decision: "decline", payout: 0, paid: false });
  expect(screen.getByText("Declined")).toBeDefined();
  expect(screen.getByText("$0.00")).toBeDefined();
  expect(screen.queryByText("Payment")).toBeNull();
  expect(screen.queryByRole("button")).toBeNull();
});

it("shows who signed off", () => {
  stubApi({});
  show({ ...APPROVED, payout: 1250, signed_off_by: "Dana Whitfield" });
  expect(screen.getByText("Dana Whitfield")).toBeDefined();
});

it("signs off a payout over the limit", async () => {
  const fetchMock = stubApi({
    "/api/handlers": HANDLERS,
    "/api/claims/CLM-1001/sign-off": { status: "decided" },
  });
  const onSignedOff = show(AWAITING);
  expect(
    screen.getByText("The payment waits for a handler's sign-off"),
  ).toBeDefined();
  const button = screen.getByRole("button", {
    name: "Sign off and pay $1,250.00",
  });
  expect((button as HTMLButtonElement).disabled).toBe(true);

  await screen.findByRole("option", { name: "Dana Whitfield" });
  expect(screen.queryByRole("option", { name: "Sam Lee" })).toBeNull();
  fireEvent.change(screen.getByLabelText("Handler"), {
    target: { value: "HND-01" },
  });
  fireEvent.click(button);

  await vi.waitFor(() => {
    expect(onSignedOff).toHaveBeenCalled();
  });
  expect(fetchMock).toHaveBeenCalledWith("/api/claims/CLM-1001/sign-off", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: '{"handler_id":"HND-01"}',
  });
});

it("shows why a sign-off failed", async () => {
  stubApi({ "/api/handlers": HANDLERS });
  const onSignedOff = show(AWAITING);
  await screen.findByRole("option", { name: "Dana Whitfield" });
  fireEvent.change(screen.getByLabelText("Handler"), {
    target: { value: "HND-01" },
  });
  fireEvent.click(screen.getByRole("button"));
  expect((await screen.findByRole("alert")).textContent).toBe("Not found");
  expect(onSignedOff).not.toHaveBeenCalled();
});
