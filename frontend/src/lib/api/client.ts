import type { ScenarioSpec, SimulationResult } from "@/lib/contracts/SimulationResult";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import type { GpsAggregate } from "@/lib/contracts/GpsAggregate";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";
import type { TravelTimePrediction } from "@/lib/contracts/TravelTimePrediction";

type ApiErrorBody = {
  error?: { code?: string; message?: string; details?: Record<string, unknown> };
};

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function responseError(response: Response): Promise<ApiError> {
  let body: ApiErrorBody = {};
  try {
    body = (await response.json()) as ApiErrorBody;
  } catch {
    // The backend may return an empty or non-JSON failure response.
  }
  return new ApiError(body.error?.message ?? `Request failed (${response.status})`, response.status, body.error?.code);
}

async function request<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, { cache: "no-store", signal });
  if (!response.ok) throw await responseError(response);
  return (await response.json()) as T;
}

export async function checkHealth(signal?: AbortSignal): Promise<void> {
  const response = await fetch("/api/v1/health", { cache: "no-store", signal });
  if (!response.ok) throw await responseError(response);
}

const jobStates = new Set<JobStatus["state"]>(["queued", "running", "succeeded", "failed", "canceled"]);
const jobLabels = new Set<JobStatus["label"]>(["observed", "simulated", "ml_estimate", "synthetic"]);

export async function startSimulation(scenario: ScenarioSpec): Promise<JobStatus> {
  const response = await fetch("/api/v1/simulations", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(scenario),
  });
  if (!response.ok) throw await responseError(response);
  const job: JobStatus = await response.json();
  if (!job?.job_id || job.type !== "simulation") throw new Error("Invalid simulation job.");
  return job;
}

export async function getSimulation(id: string, signal: AbortSignal) {
  const result = await request<SimulationResult>(`/api/v1/simulations/${encodeURIComponent(id)}`, signal);
  if (result?.run_id !== id || result.label !== "simulated") throw new Error("Unexpected simulation result.");
  return result;
}

export async function getJobStatus(jobId: string, signal?: AbortSignal): Promise<JobStatus> {
  if (!jobId.trim()) {
    throw new ApiError("Job ID is required", 400, "invalid_job_id");
  }
  const job = await request<JobStatus>(`/api/v1/jobs/${encodeURIComponent(jobId)}`, signal);
  if (
    !job ||
    job.job_id !== jobId ||
    !jobStates.has(job.state) ||
    !jobLabels.has(job.label) ||
    typeof job.progress !== "number" ||
    !Number.isFinite(job.progress) ||
    job.progress < 0 ||
    job.progress > 1
  ) {
    throw new ApiError("Unexpected job status response", 502, "invalid_job_response");
  }
  return job;
}

export async function getGpsAggregates(hourUtc: string): Promise<GpsAggregate[]> {
  const response = await request<{ aggregates: GpsAggregate[] }>(`/api/v1/gps/aggregates?hour_utc=${encodeURIComponent(hourUtc)}`);
  return response.aggregates;
}

export async function predictTravelTime(inputs: TravelTimePrediction["inputs"]): Promise<TravelTimePrediction> {
  const response = await fetch("/api/v1/gps/predictions", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(inputs),
  });
  if (!response.ok) throw await responseError(response);
  return (await response.json()) as TravelTimePrediction;
}

export function getNetworks(signal: AbortSignal) {
  return request<import("@/lib/contracts/NetworkSpec").NetworkSpec[]>("/api/v1/networks", signal);
}

export async function estimateScenario(scenario: ScenarioSpec) {
  const response = await fetch("/api/v1/predictions/scenario", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ schema_version: "1.0", label: "synthetic", scenario }),
  });
  if (!response.ok) throw await responseError(response);
  const result: import("@/lib/contracts/SurrogateResult").SurrogateResult = await response.json();
  if (result.label !== "ml_estimate" || !result.in_supported_domain) throw new Error("Unsupported estimate.");
  return result;
}

export type VideoVersionId = "default" | "tuned" | "finetuned";

export type VideoOptions = {
  clips: { clip_id: string; available: boolean; section: { start_s: number; end_s: number } }[];
  versions: { id: VideoVersionId; name: string; description: string }[];
  can_count: boolean;
  upload_limits: { max_mb: number; max_minutes: number };
};

/** One run against the manual count of the same section. The two labels say which numbers are which. */
export type VideoAccuracy = {
  analysis_id: string;
  manual_label: "observed" | "synthetic";
  detected_label: VideoAnalysis["label"];
  interval_s: number;
  manual_total: number;
  detected_total: number;
  relative_error: number | null;
  mae: number;
  mae_by_type: number;
  types: { class: string; manual: number; detected: number; mae: number }[];
  intervals: { start_s: number; zone_id: string; direction: string; manual: number; detected: number }[];
};

export const getVideoOptions = (signal?: AbortSignal) => request<VideoOptions>("/api/v1/video/clips", signal);

export async function listVideoAnalyses(signal?: AbortSignal): Promise<VideoAnalysis[]> {
  return (await request<{ analyses: VideoAnalysis[] }>("/api/v1/video/analyses", signal)).analyses;
}

const analysisPath = (id: string) => `/api/v1/video/analyses/${encodeURIComponent(id)}`;

export const videoReplayUrl = (id: string) => `${analysisPath(id)}/replay`;

export const getVideoAccuracy = (id: string, signal?: AbortSignal) =>
  request<VideoAccuracy>(`${analysisPath(id)}/accuracy`, signal);

export const getFinalVideoAccuracy = (signal?: AbortSignal) =>
  request<EvaluationArtifact>("/api/v1/video/accuracy", signal);

export async function startVideoAnalysis(clipId: string, version: VideoVersionId): Promise<JobStatus> {
  const response = await fetch("/api/v1/video/analyses", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ clip_id: clipId, version }),
  });
  if (!response.ok) throw await responseError(response);
  const job: JobStatus = await response.json();
  if (!job?.job_id || job.type !== "video_analysis") throw new Error("Invalid video analysis job.");
  return job;
}

export async function uploadVideoClip(file: File): Promise<void> {
  const response = await fetch("/api/v1/video/clips", { method: "POST", headers: { "Content-Type": file.type }, body: file });
  if (!response.ok) throw await responseError(response);
}
