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

export interface SimulationResult {
  schema_version: "1.0";
  label: "simulated";
  run_id: string;
  scenario: ScenarioSpec;
  requested: number;
  loaded: number;
  departed: number;
  arrived: number;
  unfinished: number;
  teleport_count: number;
  mean_speed_kmh: number | null;
  mean_entry_wait_s: number | null;
  mean_time_loss_s: number | null;
  mean_total_delay_s: number | null;
  mean_journey_time_s: number | null;
  completion_rate: number | null;
  trips_via_detour: number;
  run_status: "completed" | "partial" | "failed" | "no_route";
  runtime_s: number;
  sumo_version: string;
}
