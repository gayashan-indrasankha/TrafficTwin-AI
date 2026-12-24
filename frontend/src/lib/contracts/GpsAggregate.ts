/* Generated from contracts/. Do not edit by hand. */

export interface GpsAggregate {
  schema_version: "1.0";
  label: "observed" | "synthetic";
  workspace: "porto";
  cell_id: string;
  timestamp_utc: string;
  interval_s: number;
  mean_speed_kmh: number;
  count: number;
}
