import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { ClaimSummary } from "./api";
import { Queue } from "./Queue";
import { SUMMARY, stubApi } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

const CLAIMS: ClaimSummary[] = [
  SUMMARY,
  {
    ...SUMMARY,
    claim_id: "CLM-1002",
    customer_name: "Leo Hart",
    claim_type: "baggage",
    amount_claimed: 1400,
    status: "awaiting_signoff",
    decision: "approve",
    payout: 1250,
  },
  {
    ...SUMMARY,
    claim_id: "CLM-1003",
    status: "decided",
    decision: "decline",
    payout: 0,
  },
  { ...SUMMARY, claim_id: "CLM-1004", status: "in_progress" },
];

function row(claimId: string) {
  const link = screen.getByRole("link", { name: claimId });
  const tableRow = link.closest("tr");
  if (!tableRow) throw new Error(`No row for ${claimId}`);
  return within(tableRow);
}

it("lists every claim with where it stands", async () => {
  stubApi({ "/api/claims": CLAIMS });
  render(<Queue />);
  await screen.findByRole("link", { name: "CLM-1001" });
  expect(screen.getAllByRole("row")).toHaveLength(5);

  const first = row("CLM-1001");
  expect(first.getByText("Maya Patel")).toBeDefined();
  expect(first.getByText("Trip delay")).toBeDefined();
  expect(first.getByText("$420.00")).toBeDefined();
  expect(first.getByText("Waiting")).toBeDefined();

  const second = row("CLM-1002");
  expect(second.getByText("$1,400.00")).toBeDefined();
  expect(second.getByText("Waiting for sign-off")).toBeDefined();
  expect(second.getByText("Approved")).toBeDefined();
  expect(second.getByText("$1,250.00")).toBeDefined();

  expect(row("CLM-1003").getByText("Declined")).toBeDefined();
  expect(row("CLM-1004").getByText("In progress")).toBeDefined();
  expect(
    screen.getByRole("link", { name: "CLM-1002" }).getAttribute("href"),
  ).toBe("#/claims/CLM-1002");
});

it("counts the claims in each status", async () => {
  stubApi({ "/api/claims": CLAIMS });
  render(<Queue />);
  const counts = await screen.findByRole("list", { name: "Claims by status" });
  const items = within(counts).getAllByRole("listitem");
  expect(items.map((item) => item.textContent)).toEqual([
    "1Waiting",
    "1In progress",
    "1Waiting for sign-off",
    "1Decided",
  ]);
});

it("polls for changes", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  const fetchMock = stubApi({ "/api/claims": CLAIMS });
  render(<Queue />);
  await screen.findByRole("link", { name: "CLM-1001" });
  await vi.advanceTimersByTimeAsync(2000);
  expect(fetchMock.mock.calls.length).toBeGreaterThanOrEqual(2);
});

it("says when the backend is down", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  render(<Queue />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "The backend isn't responding",
  );
});
