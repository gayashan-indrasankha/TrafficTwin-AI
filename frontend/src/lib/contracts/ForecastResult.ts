/* Generated from contracts/. Do not edit by hand. */

export type ForecastResult = {
  schema_version: "1.0";
  label: "forecast_replay";
  source_id: string;
  location_id: string;
  metric: "speed" | "flow";
  origin_utc: string;
  horizons_min: [15, 30, 60];
  model_id: string;
  model_version: string;
  unit: string;
  period: {
    start_utc: string;
    end_utc: string;
  };
  /**
   * @minItems 3
   * @maxItems 3
   */
  values: [number, number, number];
  /**
   * @minItems 1
   */
  history: [
    {
      timestamp_utc: string;
      value: number | null;
    },
    ...{
      timestamp_utc: string;
      value: number | null;
    }[]
  ];
};
