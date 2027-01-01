import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import AboutPage from "./page";

afterEach(cleanup);

it("links the committed model card and explains method and limits", () => {
  render(<AboutPage />);
  for (const [name, work] of [["Gayashan", /Backend skeleton, CI/], ["Hesara", /Shared contracts, sensor ingestion, flow forecasting/],
    ["Yasith", /Shared evaluation, speed forecasting/], ["Lasal", /SUMO simulation, benchmark data/], ["Pasindu", /GPS travel-time prediction/]] as const)
    expect(screen.getByText(name, { selector: "dt" }).nextElementSibling?.textContent).toMatch(work);
  expect(screen.getByText(/select on validation data/)).toBeTruthy();
  expect(screen.getByText(/meets the test data once/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "RQ1 six-node surrogate model card" }).getAttribute("href"))
    .toContain("docs/research/RQ1_MODEL_CARD.md");
  expect(screen.getByRole("link", { name: "RQ2 SR-87 speed forecasting model card" }).getAttribute("href"))
    .toContain("docs/research/RQ2_MODEL_CARD.md");
  expect(screen.getByRole("link", { name: "RQ3 vehicle counting model card" }).getAttribute("href"))
    .toContain("docs/research/RQ3_MODEL_CARD.md");
  expect(screen.getByRole("link", { name: "RQ5 SR-87 flow model card" }).getAttribute("href"))
    .toContain("docs/research/RQ5_MODEL_CARD.md");
  const card = screen.getByRole("link", { name: "RQ6 Porto travel-time model card" });
  expect(card.getAttribute("href")).toContain("docs/research/RQ6_MODEL_CARD.md");
  expect(screen.getByText(/All recorded data is historical/)).toBeTruthy();
});
