/* Generated from contracts/. Do not edit by hand. */

export interface DatasetManifest {
  schema_version: "1.0";
  label: "synthetic" | "observed" | "simulated";
  dataset_id: string;
  source_url: string;
  licence: string;
  geography: string;
  time_zone: string;
  period: {
    start_utc: string;
    end_utc: string;
  } | null;
  interval_s: number | null;
  checksum: string;
  splits: {
    [k: string]: string;
  };
  /**
   * @minItems 0
   */
  limitations: string[];
}
