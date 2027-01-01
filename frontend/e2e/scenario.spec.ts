import { expect, test } from "@playwright/test";

test("scenario runs open and closed roads and compares matching results (synthetic API)", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const scenarios: Record<string, unknown>[] = [];
  const network = {
    schema_version: "1.0", label: "synthetic", network_id: "six-node-browser-fixture", version: "fixture-v1",
    kind: "six_node", workspace: "six-node", attribution: "Synthetic browser test fixture",
    edges: [{ id: "AB", geometry: { type: "LineString", coordinates: [[0, 0], [0.01, 0.01]] },
      length_m: 1000, lanes: 1, speed_kmh: 40 }], eligible_closures: ["AB"],
  };
  const result = (index: number) => ({
    schema_version: "1.0", label: "simulated", run_id: `run-${index}`, scenario: scenarios[index - 1],
    requested: 10, loaded: 10, departed: 10, arrived: 10, unfinished: 0,
    teleport_count: 0, trips_via_detour: index === 1 ? 0 : 10,
    mean_speed_kmh: index === 1 ? 40 : 30, mean_entry_wait_s: 0, mean_time_loss_s: 5,
    mean_total_delay_s: index === 1 ? 5 : 12, mean_journey_time_s: index === 1 ? 100 : 120,
    completion_rate: 1, run_status: "completed", runtime_s: 1, sumo_version: "synthetic-sumo-v1",
  });
  await page.route("**/api/v1/**", (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/v1/health") return route.fulfill({ json: { status: "ok" } });
    if (path === "/api/v1/networks") return route.fulfill({ json: [network] });
    if (path === "/api/v1/simulations" && route.request().method() === "POST") {
      scenarios.push(route.request().postDataJSON());
      return route.fulfill({ status: 202, json: { schema_version: "1.0", label: "synthetic",
        job_id: `job-${scenarios.length}`, type: "simulation", state: "queued", progress: 0,
        error: null, result_ref: null } });
    }
    const job = /^\/api\/v1\/jobs\/job-([12])$/.exec(path);
    if (job) return route.fulfill({ json: { schema_version: "1.0", label: "synthetic",
      job_id: `job-${job[1]}`, type: "simulation", state: "succeeded", progress: 1,
      error: null, result_ref: `run-${job[1]}` } });
    const run = /^\/api\/v1\/simulations\/run-([12])$/.exec(path);
    if (run) return route.fulfill({ json: result(Number(run[1])) });
    return route.fulfill({ status: 404, json: { error: { code: "not_found", message: "Not found" } } });
  });

  await page.goto("/scenario");
  await expect(page.getByRole("heading", { name: "Scenario Simulator" })).toBeVisible();
  await page.getByRole("button", { name: "Run simulation" }).click();
  await expect(page.getByText("Open run saved for comparison.")).toBeVisible();
  await page.getByRole("checkbox", { name: /Close road A/ }).check();
  await page.getByRole("button", { name: "Run simulation" }).click();
  await expect(page.getByRole("link", { name: "Compare runs" })).toBeVisible();
  expect(scenarios).toHaveLength(2);
  expect(scenarios[0]).toMatchObject({ network_id: network.network_id, closed_edges: [], demand_vph: 600, seed: 42 });
  expect(scenarios[1]).toMatchObject({ network_id: network.network_id, closed_edges: ["AB"], demand_vph: 600, seed: 42 });
  await page.getByRole("link", { name: "Compare runs" }).click();
  await expect(page.getByRole("heading", { name: "Compare runs" })).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "AB closed" })).toBeVisible();
  await expect(page.getByRole("row", { name: /Via detour/ }).locator("td")).toHaveText(["0", "10"]);
  await expect(page.getByText(/600 veh.*Seed 42/)).toBeVisible();
  expect(errors).toEqual([]);
});
