/* Generated from contracts/. Do not edit by hand. */

export type ScenarioSpec = {
  schema_version: "1.0";
  label: "synthetic" | "simulated";
  network_id: string;
  network_version: string;
  /**
   * @minItems 0
   */
  closed_edges: string[];
  seed: number;
  sim_end_s: number;
  route_policy: string;
  demand_vph?: number;
  factors?: {
    [k: string]: number;
  };
} & {
  [k: string]: unknown;
};

export interface SurrogateRequest {
  schema_version: "1.0";
  label: "synthetic";
  scenario: ScenarioSpec;
}
