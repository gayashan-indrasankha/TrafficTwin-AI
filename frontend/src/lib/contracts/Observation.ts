/* Generated from contracts/. Do not edit by hand. */

export type Observation = {
  schema_version: "1.0";
  label: "observed" | "synthetic";
  source_id: string;
  location_id: string;
  workspace: "bay-area";
  timestamp_utc: string;
  interval_s: number;
  metric: "speed" | "flow" | "occupancy";
  value: number | null;
  unit: string;
  quality_flag: "valid" | "missing" | "suspect";
  dataset_version: string;
};
