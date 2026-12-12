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

test("exhaustive demo path: scam + legit samples, User & Developer modes, validation, axe clean", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByRole("main", { name: "Job Fraud Check" })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  // 1. Short input validation guard
  await page.getByRole("textbox", { name: "Case description" }).fill("too short");
  await page.getByRole("button", { name: "Analyze Posting" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "at least 30 characters" })).toBeVisible();

  // 2. Load full-length sample cases & evaluate scam #1 in User Mode
  await page.getByRole("button", { name: "Load sample case" }).click();
  await expect(page.getByRole("textbox", { name: "Case description" })).not.toHaveValue("");
  await page.getByRole("button", { name: "Analyze Posting" }).click();
  await expect(page.getByText(/High Fraud Risk/)).toBeVisible();
  await expect(page.getByText("Highlighted Phrases")).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  // 3. Switch to Developer Mode Inspector and isolate spans + open JSON
  await page.getByRole("button", { name: "Developer Mode" }).click();
  await expect(page.getByText(/Developer Inspector/)).toBeVisible();
  const feeButton = page.getByRole("button", { name: /FEE_ASK/ });
  await expect(feeButton).toBeVisible();
  await feeButton.click();
  await page.getByRole("button", { name: /RAW_JSON_PAYLOAD/ }).click();
  await expectNoSeriousA11yViolations(page);

  // 4. Return to User Mode via footer: with no model API the rule checks alone never show a safe verdict
  await page.getByRole("button", { name: "[ESC] User Mode" }).click();
  await page
    .getByRole("button", { name: "Legitimate Bank PO Notification (Official Portal Fee)" })
    .click();
  await page.getByRole("button", { name: "Analyze Posting" }).click();
  await expect(page.getByRole("heading", { name: "Not Checked by the Model Yet" })).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});
