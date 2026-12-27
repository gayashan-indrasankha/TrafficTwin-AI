import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import AboutPage from "./page";

afterEach(cleanup);

it("links the committed model card and explains method and limits", () => {
  render(<AboutPage />);
  expect(screen.getByText(/Gayashan: project coordination/)).toBeTruthy();
  expect(screen.getByText(/Models are selected using validation data/)).toBeTruthy();
  const card = screen.getByRole("link", { name: "RQ6 Porto travel-time model card" });
  expect(card.getAttribute("href")).toContain("docs/research/RQ6_MODEL_CARD.md");
  expect(screen.getByText(/Recorded data is historical/)).toBeTruthy();
});
