/* Generated from contracts/. Do not edit by hand. */

export type JobStatus = {
  schema_version: "1.0";
  label: "simulated" | "observed" | "synthetic" | "ml_estimate";
  job_id: string;
  type: "simulation" | "video_analysis";
  state: "queued" | "running" | "succeeded" | "failed" | "canceled";
  progress: number;
  error: {
    code: string;
    message: string;
    details: {
      [k: string]: unknown;
    };
  } | null;
  result_ref: string | null;
  created_utc: string;
  started_utc: string | null;
  finished_utc: string | null;
};
