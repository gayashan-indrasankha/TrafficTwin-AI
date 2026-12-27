/* Generated from contracts/. Do not edit by hand. */

export interface EvaluationArtifact {
  schema_version: "1.0";
  label: "synthetic" | "observed" | "simulated" | "ml_estimate" | "forecast_replay";
  experiment: "RQ1" | "RQ2" | "RQ3" | "RQ5" | "RQ6";
  dataset_id: string;
  split: string;
  model_id: string;
  /**
   * @minItems 1
   */
  baselines: [
    {
      model_id: string;
      /**
       * @minItems 1
       */
      metrics: [
        {
          target: string;
          metric: string;
          value: number;
          unit: string;
          horizon_min?: 15 | 30 | 60;
          group?: string;
        },
        ...{
          target: string;
          metric: string;
          value: number;
          unit: string;
          horizon_min?: 15 | 30 | 60;
          group?: string;
        }[]
      ];
    },
    ...{
      model_id: string;
      /**
       * @minItems 1
       */
      metrics: [
        {
          target: string;
          metric: string;
          value: number;
          unit: string;
          horizon_min?: 15 | 30 | 60;
          group?: string;
        },
        ...{
          target: string;
          metric: string;
          value: number;
          unit: string;
          horizon_min?: 15 | 30 | 60;
          group?: string;
        }[]
      ];
    }[]
  ];
  /**
   * @minItems 1
   */
  metrics: [
    {
      target: string;
      metric: string;
      value: number;
      unit: string;
      horizon_min?: 15 | 30 | 60;
      group?: string;
    },
    ...{
      target: string;
      metric: string;
      value: number;
      unit: string;
      horizon_min?: 15 | 30 | 60;
      group?: string;
    }[]
  ];
  environment: {
    [k: string]: string;
  };
  /**
   * @minItems 0
   */
  limitations: string[];
}
