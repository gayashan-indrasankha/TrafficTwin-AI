import type { ScenarioSpec, SimulationResult } from "@/lib/contracts/SimulationResult";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import type { GpsAggregate } from "@/lib/contracts/GpsAggregate";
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
