/* Generated from contracts/. Do not edit by hand. */

export interface TravelTimePrediction {
  schema_version: "1.0";
  label: "ml_estimate";
  model_id: string;
  model_version: string;
  workspace: "porto";
  inputs: {
    origin_cell: string;
    destination_cell: string;
    departure_utc: string;
  };
  travel_time_s: number;
  in_supported_domain: boolean;
}
