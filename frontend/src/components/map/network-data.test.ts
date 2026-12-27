import { describe, expect, it } from "vitest";

import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";
import { networkFeatures, selectableEdge } from "./network-data";

const network: NetworkSpec = {
  schema_version: "1.0",
  label: "synthetic",
  network_id: "test",
  version: "1",
  kind: "six_node",
  workspace: "six-node",
  edges: [
    { id: "a", geometry: { type: "LineString", coordinates: [[0, 0], [0.001, 0]] }, length_m: 100, lanes: 1, speed_kmh: 40 },
    { id: "b", geometry: { type: "LineString", coordinates: [[0.001, 0], [0.002, 0]] }, length_m: 100, lanes: 1, speed_kmh: 40 },
  ],
  eligible_closures: ["a"],
  attribution: "Synthetic test",
};

describe("network map data", () => {
  it("keeps edge IDs and eligibility in GeoJSON features", () => {
    const features = networkFeatures(network);
    expect(features.type).toBe("FeatureCollection");
    expect(features.features.map((feature) => feature.id)).toEqual(["a", "b"]);
    expect(features.features[0].properties).toEqual({ edgeId: "a", eligible: true });
    expect(features.features[1].properties).toEqual({ edgeId: "b", eligible: false });
    expect(features.features[0].geometry.coordinates).toEqual([[0, 0], [0.001, 0]]);
  });

  it("refuses ineligible or unknown edge selections", () => {
    expect(selectableEdge(network, "a")).toBe(true);
    expect(selectableEdge(network, "b")).toBe(false);
    expect(selectableEdge(network, "missing")).toBe(false);
  });

  it("rejects invalid contract coordinates before rendering", () => {
    const invalid = structuredClone(network);
    invalid.edges[0].geometry.coordinates[0] = ["bad", 0];
    expect(() => networkFeatures(invalid)).toThrow("Invalid coordinates for edge a");
  });
});
