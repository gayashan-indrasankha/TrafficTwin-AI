import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";

export function networkFeatures(network: NetworkSpec) {
  return {
    type: "FeatureCollection" as const,
    features: network.edges.map((edge) => ({
      type: "Feature" as const,
      id: edge.id,
      properties: { edgeId: edge.id, eligible: network.eligible_closures.includes(edge.id) },
      geometry: {
        type: "LineString" as const,
        coordinates: edge.geometry.coordinates.map(([longitude, latitude]) => {
          if (
            typeof longitude !== "number" || typeof latitude !== "number" ||
            !Number.isFinite(longitude) || !Number.isFinite(latitude) ||
            Math.abs(longitude) > 180 || Math.abs(latitude) > 90
          ) {
            throw new Error(`Invalid coordinates for edge ${edge.id}`);
          }
          return [longitude, latitude];
        }),
      },
    })),
  };
}

export function selectableEdge(network: NetworkSpec, edgeId: string): boolean {
  return network.eligible_closures.includes(edgeId) && network.edges.some((edge) => edge.id === edgeId);
}
