import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import AboutPage from "./page";

afterEach(cleanup);

it("links the committed model card and explains method and limits", () => {
  render(<AboutPage />);
  expect(screen.getByText(/Gayashan: backend skeleton, CI/)).toBeTruthy();
  expect(screen.getByText(/Hesara: shared contracts, sensor ingestion, flow forecasting/)).toBeTruthy();
  expect(screen.getByText(/Yasith: shared evaluation, speed forecasting/)).toBeTruthy();
  expect(screen.getByText(/Lasal: SUMO simulation, benchmark data/)).toBeTruthy();
  expect(screen.getByText(/Pasindu: GPS travel-time prediction/)).toBeTruthy();
  expect(screen.getByText(/Models are selected using validation data/)).toBeTruthy();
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
  expect(screen.getByText(/Recorded data is historical/)).toBeTruthy();
});
