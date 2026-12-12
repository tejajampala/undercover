import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { Step } from "./api";
import { Steps } from "./Steps";
import { stubApi } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function step(step_id: number, kind: Step["kind"], content: string): Step {
  return {
    step_id,
    kind,
    content,
    created_at: `2026-12-12T10:00:0${String(step_id)}`,
  };
}

it("says when there are no steps yet", async () => {
  stubApi({ "/api/claims/CLM-1001/steps": [] });
  render(<Steps claimId="CLM-1001" />);
  expect(await screen.findByText(/No steps yet/)).toBeDefined();
});

it("lists the agent's steps in order", async () => {
  const wording = "x".repeat(300);
  stubApi({
    "/api/claims/CLM-1001/steps": [
      step(1, "tool_call", 'get_claim {"claim_id": "CLM-1001"}'),
      step(2, "tool_result", 'get_claim: {"claim_id":"CLM-1001"}'),
      step(3, "tool_result", `get_policy_wording: ${wording}`),
      step(4, "tool_call", "get_policy_wording"),
      step(5, "message", "Approved, $420.00."),
    ],
  });
  render(<Steps claimId="CLM-1001" />);
  const items = await screen.findAllByRole("listitem");
  expect(items).toHaveLength(5);
  expect(items[0]?.textContent).toBe(
    'Tool call10:00:01get_claim {"claim_id": "CLM-1001"}',
  );
  expect(items[1]?.textContent).toContain("Result");
  expect(screen.getByText(wording)).toBeDefined();
  expect(screen.getByText(`${"x".repeat(240)}…`)).toBeDefined();
  expect(items[3]?.textContent).toContain("get_policy_wording");
  expect(screen.getByText("Approved, $420.00.")).toBeDefined();
});
