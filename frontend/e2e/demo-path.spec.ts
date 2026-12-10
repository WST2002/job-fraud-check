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

test("demo path: EZ mode evaluation and Advanced mode telemetry, axe clean", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("main", { name: "Job Fraud Check" })).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("button", { name: "Load sample case" }).click();
  await expect(page.getByRole("textbox", { name: "Case description" })).not.toHaveValue("");

  await page.getByRole("button", { name: "Analyze Posting" }).click();
  await expect(page.getByText(/High Fraud Risk/)).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("button", { name: "Advanced Mode" }).click();
  await expect(page.getByText(/UEFI Inspector/)).toBeVisible();
  const feeButton = page.getByRole("button", { name: /FEE_ASK/ });
  await expect(feeButton).toBeVisible();
  await feeButton.click();
  await expectNoSeriousA11yViolations(page);
});
