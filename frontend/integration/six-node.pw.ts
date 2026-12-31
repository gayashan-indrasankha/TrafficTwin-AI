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
