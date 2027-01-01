import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const fixture = JSON.parse(readFileSync(resolve(import.meta.dirname, "../../data/fixtures/evaluation_tt036.json"), "utf8"));

test("evaluation page: labelled synthetic comparisons, groups, plots and model cards", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.route("**/api/v1/health", (route) => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/evaluations", (route) => route.fulfill({ json: [fixture] }));
  await page.goto("/evaluation");
  const section = page.getByRole("region", { name: "RQ2 evaluations" });
  await expect(section.getByText("Synthetic", { exact: true }).first()).toBeVisible();
  await expect(section.getByRole("columnheader", { name: "Baseline: synthetic-persistence" })).toBeVisible();
  await expect(section.getByRole("row", { name: "speed MAE km/h 15 Overall 4 3", exact: true })).toBeVisible();
  await expect(section.getByRole("row", { name: "speed R2 1 15 Overall -2 -1", exact: true })).toBeVisible();
  await expect(section.getByText(fixture.limitations[0], { exact: true })).toBeVisible();
  const scatter = section.getByRole("region", { name: "Predicted vs actual: speed (km/h), 15 min, overall" });
  const residual = section.getByRole("region", { name: "Residuals: speed (km/h), 15 min, overall" });
  await expect(scatter.locator(".recharts-scatter-symbol")).toHaveCount(2);
  await expect(residual.locator(".recharts-scatter-symbol")).toHaveCount(2);
  await expect(scatter.locator(".recharts-reference-line")).toHaveCount(1);
  await expect(residual.locator(".recharts-reference-line")).toHaveCount(1);
  await section.getByLabel("Metric group").selectOption("sensor:example");
  await expect(section.getByRole("row", { name: "speed MAE km/h 30 sensor:example 0 Unavailable", exact: true })).toBeVisible();
  for (const rq of ["RQ1", "RQ2", "RQ3", "RQ5", "RQ6"]) {
    await expect(page.getByRole("link", { name: `${rq} model card`, exact: true })).toHaveAttribute("href", new RegExp(`/docs/research/${rq}_MODEL_CARD.md$`));
  }
  await page.setViewportSize({ width: 375, height: 812 });
  // The charts need a moment to shrink after the resize.
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  expect(errors).toEqual([]);
});

test("evaluation page: empty and failed API responses never substitute metrics", async ({ page }) => {
  await page.route("**/api/v1/health", (route) => route.fulfill({ json: { status: "ok" } }));
  let fail = false;
  await page.route("**/api/v1/evaluations", (route) => route.fulfill(fail ?
    { status: 503, json: { error: { code: "unavailable", message: "Saved results unavailable" } } } : { json: [] }));
  await page.goto("/evaluation");
  await expect(page.getByRole("heading", { name: "No saved evaluations", exact: true })).toBeVisible();
  await expect(page.getByRole("table")).toHaveCount(0);
  fail = true;
  await page.reload();
  await expect(page.getByRole("alert").filter({ hasText: "Saved results unavailable" })).toBeVisible();
  await expect(page.getByRole("table")).toHaveCount(0);
});
