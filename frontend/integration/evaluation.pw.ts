import { expect, test } from "@playwright/test";
import { readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";
import type { EvaluationArtifact } from "../src/lib/contracts/EvaluationArtifact";
import { evaluationChoices } from "../src/components/evaluation/evaluation-data";

function savedFiles(directory: string): string[] {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => entry.isDirectory() ?
    savedFiles(join(directory, entry.name)) : /^evaluation.*\.json$/.test(entry.name) ? [join(directory, entry.name)] : []);
}

test("all committed evaluations: real API to page, every record and comparison cell", async ({ page }) => {
  const expected: EvaluationArtifact[] = savedFiles(resolve(import.meta.dirname, "../../artifacts")).sort()
    .map((path) => JSON.parse(readFileSync(path, "utf8")));
  const response = await page.request.get("/api/v1/evaluations");
  expect(response.ok()).toBe(true);
  const returned: EvaluationArtifact[] = await response.json();
  expect(returned).toEqual(expected);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/evaluation");
  let cellsChecked = 0;
  for (const rq of ["RQ1", "RQ2", "RQ3", "RQ5", "RQ6"] as const) {
    const section = page.getByRole("region", { name: `${rq} evaluations`, exact: true });
    const artifacts = evaluationChoices(returned.filter((a) => a.experiment === rq)).map((choice) => choice.artifact);
    expect(artifacts.length).toBeGreaterThan(0);
    const picker = section.getByLabel(`${rq} evaluation record`);
    await expect(picker.locator("option")).toHaveCount(artifacts.length);
    const texts = await picker.locator("option").allTextContents();
    expect(new Set(texts).size).toBe(texts.length);
    if (rq === "RQ1") expect(texts.every((text) => text.includes("target:"))).toBe(true);
    if (rq === "RQ2" || rq === "RQ6") {
      const baselineIds = new Set(artifacts.flatMap((a) => a.baselines.map((b) => b.model_id)));
      expect(artifacts[0].split).toMatch(/(?:^|\.)test$/);
      expect(baselineIds.has(artifacts[0].model_id)).toBe(false);
      if (rq === "RQ2") expect(artifacts[0].environment.primary_selected).toBe("True");
      await expect(section.getByRole("columnheader", { name: `Model: ${artifacts[0].model_id}`, exact: true })).toBeVisible();
    }
    for (const [index, artifact] of artifacts.entries()) {
      await picker.selectOption(String(index));
      await section.getByRole("combobox", { name: /^Metric group/ }).selectOption("*");
      await expect(section.getByText(`Dataset: ${artifact.dataset_id}`, { exact: false }).first()).toContainText(`Split: ${artifact.split}`);
      for (const limitation of new Set(artifact.limitations)) await expect(section.getByText(limitation, { exact: true }))
        .toHaveCount(artifact.limitations.filter((value) => value === limitation).length);
      const models = [{ model_id: artifact.model_id, metrics: artifact.metrics }, ...artifact.baselines];
      const keys: string[] = [];
      const dimensions = new Map<string, typeof artifact.metrics[number]>();
      const keyOf = (m: typeof artifact.metrics[number]) => JSON.stringify([m.target, m.metric, m.unit, m.horizon_min ?? null, m.group ?? null]);
      for (const model of models) for (const m of model.metrics) {
        const key = keyOf(m);
        if (!dimensions.has(key)) keys.push(key);
        dimensions.set(key, m);
      }
      const expectedCells = keys.map((key) => {
        const m = dimensions.get(key)!;
        return [m.target, m.metric, m.unit, String(m.horizon_min ?? "Not applicable"), m.group ?? "Overall",
          ...models.map((model) => {
            const matched = model.metrics.find((metric) => keyOf(metric) === key);
            return matched ? Number(matched.value.toPrecision(6)).toString() : "Unavailable";
          })];
      });
      await expect(section.locator("tbody tr")).toHaveCount(expectedCells.length);
      const actualCells = await section.locator("tbody tr").evaluateAll((rows) => rows.map((row) =>
        [...row.querySelectorAll("th,td")].map((cell) => cell.textContent)));
      expect(actualCells).toEqual(expectedCells);
      cellsChecked += expectedCells.reduce((sum, row) => sum + row.length, 0);
      if (!artifact.environment.diagnostic_points) await expect(section.getByText(/Plots unavailable/)).toHaveCount(1);
    }
    console.log(`${rq}: ${artifacts.length} saved records checked.`);
  }
  await expect(page.getByRole("link", { name: "RQ3 model card", exact: true })).toHaveAttribute("href", /docs\/research\/RQ3_MODEL_CARD.md$/);
  expect(errors).toEqual([]);
  console.log(`Read-only evidence: ${returned.length} saved artifacts; ${cellsChecked} displayed table cells checked; all five RQs; no inference or scoring.`);
});
