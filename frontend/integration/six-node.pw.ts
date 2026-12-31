import { test, expect } from "@playwright/test";

test("six-node shell reaches SUMO and retrieves both routes", async ({ page }) => {
  await page.goto("/scenario");
  for (const closed of [false, true]) {
    if (closed) await page.getByRole("checkbox", { name: "Close road A–B" }).check();
    const post = page.waitForResponse(
      (r) => r.url().endsWith("/api/v1/simulations") && r.request().method() === "POST",
    );
    const fetched = page.waitForResponse((r) => r.url().includes("/api/v1/simulations/sumo-"), {
      timeout: 90_000,
    });
    void fetched.catch(() => {}); // The status assertion below reports an earlier job failure.
    await page.getByRole("button", { name: "Run simulation" }).click();
    const response = await post;
    expect(response.status()).toBe(202);
    const job = await response.json();
    expect(job.state).toBe("queued");
    await expect(page.getByText("Succeeded", { exact: true })).toBeVisible({ timeout: 90_000 });
    const status = await (await page.request.get("/api/v1/jobs/" + job.job_id)).json();
    const result = await (await fetched).json();
    expect(result.run_id).toBe(status.result_ref);
    expect(result.label).toBe("simulated");
    expect(result.scenario.closed_edges).toEqual(closed ? ["AB"] : []);
    expect(result.run_status).toBe("completed");
    expect(result.arrived).toBeGreaterThan(0);
    expect(result.trips_via_detour).toBe(closed ? result.arrived : 0);
    await expect(page.getByText("Run completed")).toBeVisible();
    await expect(page.getByText(result.run_id, { exact: false })).toBeVisible();
    await expect(page.locator("dl").getByText(String(result.arrived), { exact: true }).first()).toBeVisible();
    console.log(
      JSON.stringify({
        closed,
        job: job.job_id,
        state: status.state,
        run: result.run_id,
        arrived: result.arrived,
        viaDetour: result.trips_via_detour,
        version: result.sumo_version,
      }),
    );
    if (closed) {
      await page.getByRole("link", { name: "Compare runs" }).click();
      await expect(page.getByRole("columnheader", { name: "AB closed" })).toBeVisible();
      const detours = page.getByRole("row", { name: /Via detour/ });
      await expect(detours.locator("td")).toHaveText(["0", String(result.arrived)]);
      await expect(page.getByText(/600 veh.*Seed 42/)).toBeVisible();
    }
    await page.screenshot({
      path: test.info().outputPath(closed ? "closed.png" : "open.png"),
      fullPage: true,
    });
  }
});

test("mobile closure preview and input validation", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/scenario");
  const closure = page.getByRole("checkbox", { name: "Close road A–B" });
  await closure.check();
  await expect(page.getByText("A–B closed", { exact: true })).toBeVisible();
  await expect(page.getByText("2.1 km · schematic")).toBeVisible();
  await page.getByLabel("Demand (veh/h)").fill("1500");
  await expect(page.getByRole("button", { name: "Run simulation" })).toBeDisabled();
  expect(await page.evaluate(() => document.body.scrollWidth)).toBeLessThanOrEqual(375);
});

test("scenario pages share navigation and explain the model and SR-87 limits", async ({ page }) => {
  const sidebar = page.locator("aside").first();
  await page.goto("/about");
  const background = await sidebar.evaluate((el) => getComputedStyle(el).backgroundColor);
  await page.goto("/scenario");
  await expect(sidebar).toHaveCSS("background-color", background);
  const notice = page.getByText(/SR-87 demand is synthetic and has not been calibrated/);
  await expect(notice).toHaveCount(0);
  await page.route("**/api/v1/predictions/scenario", (route) =>
    route.fulfill({
      json: {
        schema_version: "1.0", label: "ml_estimate", model_id: "fixture", model_version: "v1",
        predictions: { mean_speed_kmh: 40 }, units: { mean_speed_kmh: "km/h" }, in_supported_domain: true,
      },
    }),
  );
  await page.getByRole("button", { name: "ML estimate" }).click();
  await expect(page.getByText(/baseline was more accurate on both v1 validation and test/)).toBeVisible();
  await expect(page.getByText(/overestimated the increase in journey time.*17 seconds/)).toBeVisible();
  await expect(page.getByRole("link", { name: "RQ1 model card" })).toHaveAttribute(
    "href", /\/docs\/research\/RQ1_MODEL_CARD\.md$/,
  );
  await page.getByLabel("Network", { exact: true }).selectOption({ label: "SR-87 northbound · San Jose" });
  await expect(notice).toBeVisible();
  await expect(page.getByRole("link", { name: "RQ1 model card" })).toHaveCount(0);
  await page.route("**/api/v1/simulations/sumo-*", (route) => {
    const closed = route.request().url().endsWith("closed");
    return route.fulfill({
      json: {
        run_id: closed ? "sumo-closed" : "sumo-open", label: "simulated",
        scenario: { network_id: "sr87-n", network_version: "sr87-n-v1", seed: 42, demand_vph: 300,
          sim_end_s: 3600, route_policy: "fastest", closed_edges: closed ? ["849818316"] : [] },
        sumo_version: "1.29.0", run_status: "completed", requested: 75, loaded: 75, departed: 75,
        arrived: 75, unfinished: 0, trips_via_detour: closed ? 75 : 0, teleport_count: 0,
        completion_rate: 1, mean_speed_kmh: 45, mean_total_delay_s: 5, mean_journey_time_s: 200,
      },
    });
  });
  await page.goto("/scenario/compare?open=sumo-open&closed=sumo-closed");
  await expect(notice).toBeVisible();
  await expect(sidebar).toHaveCSS("background-color", background);
});
