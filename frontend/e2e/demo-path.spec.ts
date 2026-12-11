import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function expectNoSeriousA11yViolations(page: Page) {
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  const blocking = violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => `${v.impact}: ${v.id} (${v.nodes.length}) ${v.helpUrl}`);
  expect(blocking, blocking.join("\n")).toEqual([]);
}

test("exhaustive demo path: scam + legit samples, EZ & Advanced modes, validation, axe clean", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByRole("main", { name: "Job Fraud Check" })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  // 1. Short input validation guard
  await page.getByRole("textbox", { name: "Case description" }).fill("too short");
  await page.getByRole("button", { name: "Analyze Posting" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "at least 30 characters" })).toBeVisible();

  // 2. Load full-length sample cases & evaluate scam #1 in EZ Mode
  await page.getByRole("button", { name: "Load sample case" }).click();
  await expect(page.getByRole("textbox", { name: "Case description" })).not.toHaveValue("");
  await page.getByRole("button", { name: "Analyze Posting" }).click();
  await expect(page.getByText(/High Fraud Risk/)).toBeVisible();
  await expect(page.getByText("Highlighted Phrases")).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  // 3. Switch to Advanced Mode UEFI Inspector and isolate spans + open JSON
  await page.getByRole("button", { name: "Advanced Mode" }).click();
  await expect(page.getByText(/UEFI Inspector/)).toBeVisible();
  const feeButton = page.getByRole("button", { name: /FEE_ASK/ });
  await expect(feeButton).toBeVisible();
  await feeButton.click();
  await page.getByRole("button", { name: /RAW_JSON_PAYLOAD/ }).click();
  await expectNoSeriousA11yViolations(page);

  // 4. Return to EZ Mode via UEFI footer and verify legitimate Bank PO notification passes
  await page.getByRole("button", { name: "[ESC] EZ Mode" }).click();
  await page
    .getByRole("button", { name: "Legitimate Bank PO Notification (Official Portal Fee)" })
    .click();
  await page.getByRole("button", { name: "Analyze Posting" }).click();
  await expect(page.getByRole("heading", { name: "No Red Flags Found" })).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});
