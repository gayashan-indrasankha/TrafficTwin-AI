import { expect, it } from "vitest";
import { placeOf } from "./periods";

it.each([
  ["Porto, Portugal", "porto"],
  ["Pettah, Colombo, Sri Lanka", "team-cctv"],
  ["California, USA (District 4 for Bay Area candidate stations)", "bay-area"],
  ["Synthetic six-node network", "six-node"],
  ["Somewhere new", null],
])("reads the place from %s", (geography, place) => {
  expect(placeOf({ dataset_id: "x", geography })).toBe(place);
});
