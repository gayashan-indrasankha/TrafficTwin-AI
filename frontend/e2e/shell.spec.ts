import { expect, test } from "@playwright/test";

test("opens the shell and synthetic component demo", async ({ page }) => {
  const browserErrors: string[] = [];
  page.on("pageerror", (error) => browserErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error" && /worker failed to load/i.test(message.text())) browserErrors.push(message.text());
  });
  await page.route("https://tile.openstreetmap.org/**", (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "TrafficTwin AI" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Open page" }).last()).toHaveAttribute("href", "/about");

  await page.goto("/components-demo");
  await expect(page.getByRole("heading", { name: "Shared components demo" })).toBeVisible();
  await expect(page.getByText("Synthetic", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("Network roads loaded")).toBeVisible();
  await expect(page.getByText(/Map worker failed to load/)).toHaveCount(0);
  await expect(page.getByRole("link", { name: /OpenStreetMap contributors/ })).toHaveAttribute("href", "https://www.openstreetmap.org/copyright");
  await expect(page.getByRole("button", { name: "edge-a" })).toBeEnabled();
  await expect(page.getByRole("button", { name: "edge-b" })).toHaveCount(0);
  await page.getByRole("button", { name: "edge-a" }).click();
  await expect(page.getByText("Selected edge: edge-a")).toBeVisible();
  const historyChart = page.getByRole("region", { name: "Speed history and forecast" });
  const chartDots = historyChart.locator(".recharts-line-dots circle");
  await expect(chartDots).toHaveCount(4);
  const x = await chartDots.evaluateAll((dots) => dots.map((dot) => Number(dot.getAttribute("cx"))));
  expect(x[1] - x[0]).toBeCloseTo(2 * (x[2] - x[1]), 0);
  await expect(page.getByText("Unavailable: Missing")).toBeVisible();
  await expect(page.getByRole("region", { name: "Predicted vs actual" }).locator(".recharts-reference-line")).toHaveCount(1);
  expect(browserErrors).toEqual([]);
});
