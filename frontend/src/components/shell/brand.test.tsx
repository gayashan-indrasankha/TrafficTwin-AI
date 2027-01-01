import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { render } from "@testing-library/react";
import { expect, it } from "vitest";
import { BrandMark } from "./brand";

const drawing = (svg: Element) => [...svg.children].map((shape) => [shape.tagName, shape.getAttribute("d"), shape.getAttribute("fill"),
  ...["stroke", "stroke-width", "stroke-dasharray"].map((name) => shape.getAttribute(name))]);

it("the browser-tab icon has the same drawing as the logo in the menu", () => {
  const icon = new DOMParser().parseFromString(readFileSync(resolve(process.cwd(), "src/app/icon.svg"), "utf8"), "image/svg+xml");
  const { container } = render(<BrandMark />);
  expect(drawing(container.querySelector("svg")!)).toHaveLength(3);
  expect(drawing(container.querySelector("svg")!)).toEqual(drawing(icon.documentElement));
});
