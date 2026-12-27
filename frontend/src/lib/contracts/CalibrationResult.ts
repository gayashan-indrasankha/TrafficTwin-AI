/* Generated from contracts/. Do not edit by hand. */

export type CalibrationResult = {
  schema_version: "1.0";
  label: "synthetic" | "simulated";
  network_id: string;
  /**
   * @minItems 1
   */
  mapping: [
    {
      sensor_id: string;
      edge_id: string;
    },
    ...{
      sensor_id: string;
      edge_id: string;
    }[]
  ];
  params: {
    [k: string]: number;
  };
  fit_window: {
    start_utc: string;
    end_utc: string;
  };
  holdout_window: {
    start_utc: string;
    end_utc: string;
  };
  metrics: {
    uncalibrated: {
      count_mae: number;
      count_rmse: number;
      geh: number;
    };
    calibrated: {
      count_mae: number;
      count_rmse: number;
      geh: number;
    };
  };
  data_label: "observed" | "synthetic";
};
