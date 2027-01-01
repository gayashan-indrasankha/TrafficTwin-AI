import { expect, test, type Locator } from "@playwright/test";

async function contrastRatio(locator: Locator) {
  return locator.evaluate((element) => {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 1;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    if (!context) throw new Error("Canvas is required for the contrast check");
    const color = (value: string) => {
      context.clearRect(0, 0, 1, 1);
      context.fillStyle = value;
      context.fillRect(0, 0, 1, 1);
      return [...context.getImageData(0, 0, 1, 1).data];
    };
    const luminance = (rgb: number[]) => {
      const [r, g, b] = rgb.slice(0, 3).map((value) => {
        const channel = value / 255;
        return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    let ancestor: Element | null = element;
    let background = [255, 255, 255, 255];
    while (ancestor) {
      const candidate = color(getComputedStyle(ancestor).backgroundColor);
      if (candidate[3] === 255) { background = candidate; break; }
      ancestor = ancestor.parentElement;
    }
    const style = getComputedStyle(element);
    const foreground = luminance(color(element instanceof SVGElement && style.fill !== "none" ? style.fill : style.color));
    const behind = luminance(background);
    return (Math.max(foreground, behind) + 0.05) / (Math.min(foreground, behind) + 0.05);
  });
}

test("shared navigation and forecast legend have readable text contrast", async ({ page }) => {
  await page.goto("/components-demo");
  await expect(page.getByRole("heading", { name: "Shared components demo" })).toBeVisible();
  const workspace = page.getByText("Workspace", { exact: true });
  const subtitle = page.getByText("Traffic decision support", { exact: true });
  const legend = page.locator(".recharts-legend-wrapper").getByText("Forecast", { exact: true });
  for (const item of [workspace, subtitle, legend]) {
    await expect(item).toBeVisible();
    expect(await contrastRatio(item)).toBeGreaterThanOrEqual(4.5);
  }
  await expect(page.locator(".recharts-legend-wrapper").getByText("History", { exact: true })).toBeVisible();
  await expect(page.getByRole("list", { name: "Bar values and data labels" })).toBeVisible();
  const equality = page.getByText("y = x", { exact: true });
  await expect(equality).toBeVisible();
  expect(await contrastRatio(equality)).toBeGreaterThanOrEqual(4.5);
});

test("skip link and mobile menu work from the keyboard", async ({ page }) => {
  await page.goto("/about");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "RQ1 six-node surrogate model card" })).toBeFocused();

  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/about");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await expect(page.locator("summary")).toBeFocused();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Dashboard" })).toBeFocused();
});

test("primary button text keeps readable contrast on hover", async ({ page }) => {
  await page.goto("/forecasting");
  const button = page.getByRole("button", { name: "Speed", exact: true });
  await expect(button).toBeVisible();
  await button.hover();
  // The colour changes gradually, so wait for the end before measuring.
  await button.evaluate((element) => Promise.all(element.getAnimations().map((animation) => animation.finished)));
  expect(await contrastRatio(button)).toBeGreaterThanOrEqual(4.5);
});
