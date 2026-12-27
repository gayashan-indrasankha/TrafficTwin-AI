import { describe, expect, it } from "vitest";

import { pages } from "./navigation";

describe("architecture navigation", () => {
  it("has nine distinct page groups with a dashboard entry", () => {
    expect(pages).toHaveLength(9);
    expect(pages[0].href).toBe("/");
    expect(new Set(pages.map((page) => page.href)).size).toBe(pages.length);
    expect(pages.every((page) => page.title && page.description)).toBe(true);
  });
});
