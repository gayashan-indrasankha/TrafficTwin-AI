import { expect, it } from "vitest";
import { outline, speedColor } from "./cells";

it("draws the square between the edges of a Porto cell", () => {
  expect(outline("porto-g01--861-4114")).toEqual([[-8.61, 41.14], [-8.6, 41.14], [-8.6, 41.15], [-8.61, 41.15], [-8.61, 41.14]]);
});

it("refuses a name that is not a Porto cell", () => {
  expect(() => outline("lisbon-1-2")).toThrow("Invalid Porto cell");
});

it("stays inside the colour scale for very low and very high speeds", () => {
  expect(speedColor(-5)).toBe(speedColor(0));
  expect(speedColor(95)).toBe(speedColor(60));
  expect(speedColor(10)).not.toBe(speedColor(20));
});
