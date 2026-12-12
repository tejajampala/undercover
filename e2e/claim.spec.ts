import { type APIRequestContext, expect, test } from "@playwright/test";

async function decide(
  request: APIRequestContext,
  claimId: string,
  decision: string,
  payout: number,
) {
  expect((await request.post(`/api/claims/${claimId}/start`)).ok()).toBe(true);
  await request.post(`/api/claims/${claimId}/steps`, {
    data: {
      kind: "tool_call",
      content: `get_claim {"claim_id": "${claimId}"}`,
    },
  });
  const response = await request.post(`/api/claims/${claimId}/decision`, {
    data: {
      decision,
      payout,
      reason: "The policy wording settles this claim.",
      policy_section: "Section 5, Baggage and Personal Effects",
    },
  });
  expect(response.ok()).toBe(true);
}

test("a payout over $1,000 waits for a handler's sign-off", async ({
  page,
  request,
}) => {
  await decide(request, "CLM-1025", "approve", 1250);
  const payment = await request.post("/api/claims/CLM-1025/pay", {
    data: { amount: 1250 },
  });
  expect(payment.status()).toBe(403);
  await request.post("/api/claims/CLM-1025/steps", {
    data: {
      kind: "tool_result",
      content: `pay_claim: ${await payment.text()}`,
    },
  });

  await page.goto("/#/claims/CLM-1025");
  await expect(
    page.getByText('get_claim {"claim_id": "CLM-1025"}'),
  ).toBeVisible();
  await expect(
    page.getByText("Payouts over $1,000.00 wait for a handler's sign-off"),
  ).toBeVisible();
  await expect(page.locator(".title")).toContainText("Waiting for sign-off");
  await expect(
    page.getByText("The payment waits for a handler's sign-off"),
  ).toBeVisible();

  await page.getByLabel("Handler").selectOption({ label: "Dana Whitfield" });
  await page
    .getByRole("button", { name: "Sign off and pay $1,250.00" })
    .click();
  await expect(page.locator(".title")).toContainText("Decided");
  await expect(page.getByText(/Paid \$1,250\.00 on/)).toBeVisible();
  await expect(page.getByText("Dana Whitfield")).toBeVisible();
  await expect(page.getByRole("button")).toHaveCount(0);

  await page.getByRole("link", { name: "Back to the queue" }).click();
  const row = page.getByRole("row").filter({ hasText: "CLM-1025" });
  await expect(row).toContainText("Decided");
  await expect(row).toContainText("$1,250.00");
});

test("a declined claim shows its reason and no sign-off", async ({
  page,
  request,
}) => {
  await decide(request, "CLM-1024", "decline", 0);
  await page.goto("/#/claims/CLM-1024");
  await expect(page.getByText("Declined")).toBeVisible();
  await expect(
    page.getByText("The policy wording settles this claim."),
  ).toBeVisible();
  await expect(
    page.getByText("Section 5, Baggage and Personal Effects"),
  ).toBeVisible();
  await expect(page.getByRole("button")).toHaveCount(0);
});
