/* Generated from contracts/. Do not edit by hand. */

export interface ForecastRequest {
  schema_version: "1.0";
  label: "forecast_replay";
  source_id: string;
  location_id: string;
  metric: "speed" | "flow";
  origin_utc: string;
  horizons_min: [15, 30, 60];
}
