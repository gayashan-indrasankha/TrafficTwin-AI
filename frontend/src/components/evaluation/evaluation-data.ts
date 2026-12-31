import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";

export type Metric = EvaluationArtifact["metrics"][number];
export const experiments = ["RQ1", "RQ2", "RQ3", "RQ5", "RQ6"] as const;
const dimensionKey = (m: Metric) => JSON.stringify([m.target, m.metric, m.unit, m.horizon_min ?? null, m.group ?? null]);

/** Match dimensions, never array positions or different units. Keep baseline-only metrics. */
export function comparisonRows(artifact: EvaluationArtifact) {
  const series = [artifact.metrics, ...artifact.baselines.map((baseline) => baseline.metrics)];
  const dimensions = new Map<string, Metric>();
  for (const metrics of series) for (const metric of metrics) dimensions.set(dimensionKey(metric), metric);
  return [...dimensions].map(([key, metric]) => ({
    key, metric, values: series.map((metrics) => metrics.find((m) => dimensionKey(m) === key)?.value ?? null),
  }));
}

export type Diagnostic = {
  target: string; unit: string; horizon_min?: 15 | 30 | 60; group?: string;
  points: { actual: number; predicted: number }[];
};

/** Optional saved pairs, never generated from summary metrics or model inference. */
export function diagnostics(artifact: EvaluationArtifact): Diagnostic[] {
  const encoded = artifact.environment.diagnostic_points;
  if (!encoded) return [];
  try {
    const data: unknown = JSON.parse(encoded);
    if (!Array.isArray(data) || !data.length) return [];
    return data.filter((item): item is Diagnostic => {
      if (!item || typeof item.target !== "string" || !item.target || typeof item.unit !== "string" || !item.unit ||
          (item.horizon_min !== undefined && ![15, 30, 60].includes(item.horizon_min)) ||
          (item.group !== undefined && (typeof item.group !== "string" || !item.group)) ||
          !Array.isArray(item.points) || !item.points.length || item.points.length > 2000) return false;
      return item.points.every((p: { actual?: unknown; predicted?: unknown } | null) => p &&
        typeof p.actual === "number" && Number.isFinite(p.actual) &&
        typeof p.predicted === "number" && Number.isFinite(p.predicted) && Number.isFinite(p.predicted - p.actual));
    });
  } catch { return []; }
}
