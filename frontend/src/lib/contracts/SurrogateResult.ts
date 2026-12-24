/* Generated from contracts/. Do not edit by hand. */

export interface SurrogateResult {
  schema_version: "1.0";
  label: "ml_estimate";
  model_id: string;
  model_version: string;
  predictions: {
    [k: string]: number;
  };
  units: {
    [k: string]: string;
  };
  in_supported_domain: boolean;
}
