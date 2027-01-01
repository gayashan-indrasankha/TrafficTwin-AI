/** The four places of the project. They are never joined, so each one has its own sign and colour. */
export type PlaceId = "bay-area" | "porto" | "team-cctv" | "six-node";

export const places: Record<PlaceId, { name: string; region: string; color: string; route?: string }> = {
  "bay-area": { name: "SR-87 North", region: "San José, USA", color: "var(--place-bay-area)", route: "87" },
  porto: { name: "Porto", region: "Portugal", color: "var(--place-porto)" },
  "team-cctv": { name: "Pettah", region: "Colombo, Sri Lanka", color: "var(--place-team-cctv)" },
  "six-node": { name: "Six-node network", region: "Artificial test road", color: "var(--place-six-node)" },
};
