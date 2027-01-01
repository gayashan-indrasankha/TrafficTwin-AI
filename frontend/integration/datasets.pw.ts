import { expect, test } from "@playwright/test";
import { readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";
import type { DatasetManifest } from "../src/lib/contracts/DatasetManifest";

test("every committed manifest: list/detail, fields, split descriptions and permitted fixture", async ({ page }) => {
  const folder = resolve(import.meta.dirname, "../../data/manifests");
  const manifests: DatasetManifest[] = readdirSync(folder).filter((name) => name.endsWith(".json")).sort().map((name) => JSON.parse(readFileSync(join(folder, name), "utf8")));
  const list = await page.request.get("/api/v1/datasets");
  expect(list.ok()).toBe(true);
  expect(await list.json()).toEqual(manifests);
  const errors: string[] = [];
  page.on("pageerror", (issue) => errors.push(issue.message));
  await page.goto("/datasets");
  const places = page.getByRole("navigation", { name: "Datasets by place" });
  await expect(places.getByRole("button")).toHaveCount(manifests.length);
  for (const manifest of manifests) {
    await places.getByRole("button", { name: manifest.dataset_id, exact: true }).click();
    const section = page.getByRole("region", { name: "Dataset manifest", exact: true });
    await expect(section.getByRole("heading", { name: manifest.dataset_id, exact: true })).toBeVisible();
    const detail = await page.request.get(`/api/v1/datasets/${encodeURIComponent(manifest.dataset_id)}`);
    expect(await detail.json()).toEqual(manifest);
    const fields = await section.locator("dl > div").evaluateAll((items) => Object.fromEntries(items.map((item) => [item.querySelector("dt")!.textContent, item.querySelector("dd")!.textContent])));
    expect(fields).toEqual({
      "Dataset ID": manifest.dataset_id, "Schema version": manifest.schema_version, Licence: manifest.licence, Geography: manifest.geography,
      "Time zone": manifest.time_zone, "Period start (UTC)": manifest.period?.start_utc ?? "Not recorded / not applicable",
      "Period end (UTC)": manifest.period?.end_utc ?? "Not recorded / not applicable",
      "Interval (seconds)": manifest.interval_s === null ? "Not recorded / not applicable" : String(manifest.interval_s),
      Checksum: manifest.checksum, Source: manifest.source_url,
    });
    const splitRows = await section.getByRole("table", { name: "Dataset split metadata" }).locator("tbody tr").evaluateAll((rows) => rows.map((row) => [...row.querySelectorAll("th,td")].slice(0, 2).map((cell) => cell.textContent)));
    expect(splitRows).toEqual(Object.entries(manifest.splits));
    for (const limit of new Set(manifest.limitations)) await expect(section.getByText(limit, { exact: true })).toHaveCount(manifest.limitations.filter((text) => text === limit).length);
    if (manifest.dataset_id === "pems-bay-corridor-synthetic-v1") {
      const sample = section.getByRole("table", { name: "Synthetic fixture sample rows" });
      await expect(sample.locator("tbody tr")).toHaveCount(5);
      await expect(section.getByText(/Speeds are mph/)).toBeVisible();
      const response = await page.request.get(`/api/v1/datasets/${manifest.dataset_id}/sample`);
      expect(response.headers()["x-data-label"]).toBe("synthetic");
      expect(await response.text()).toBe(readFileSync(resolve(folder, "../fixtures/pems_bay_corridor_synthetic.csv"), "utf8"));
    } else {
      await expect(section.getByText(/No permitted sample available/)).toBeVisible();
    }
    if (manifest.dataset_id === "six-node-benchmark-v1") await expect(section.getByText("160 runs", { exact: true })).toBeVisible();
    if (manifest.dataset_id.endsWith("rq6-split-v1")) await expect(section.getByText("176175 trips", { exact: true })).toBeVisible();
  }
  // A phone has no room for the list, so it gets a select box with the same datasets.
  await page.setViewportSize({ width: 375, height: 812 });
  const picker = page.getByRole("combobox", { name: /^Dataset/ });
  await expect(picker.locator("option")).toHaveCount(manifests.length);
  await picker.selectOption(manifests[0].dataset_id);
  await expect(page.getByRole("heading", { name: manifests[0].dataset_id, exact: true })).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  expect(errors).toEqual([]);
  console.log(`Read-only evidence: all ${manifests.length} manifests listed; every detail field and split description matched; only the synthetic fixture exposed.`);
});
