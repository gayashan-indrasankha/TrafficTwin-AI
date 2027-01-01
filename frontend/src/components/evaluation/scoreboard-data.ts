import type { DataLabel } from "@/components/status/data-label-badge";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";

export type Score = {
  key: string; experiment: EvaluationArtifact["experiment"]; name: string; unit: string; label: DataLabel;
  model: number; baseline: number; baselineId: string;
};

const targets: Record<string, string> = { mean_speed_kmh: "speed", mean_total_delay_s: "delay", mean_journey_time_s: "journey time" };
const sets: Record<string, string> = { test: "v1", v2_in_range: "v2 in range", v2_high_demand: "v2 high demand" };

/** The saved test of each final model. Validation runs, baselines and models that were not chosen are left out. */
function isFinalTest(item: EvaluationArtifact, all: EvaluationArtifact[]) {
  if (/(^|[._ -])val/i.test(item.split) || item.environment?.primary_selected?.toLowerCase() === "false") return false;
  // A tuned version that later became a baseline of a newer model is not the final model.
  return !all.some((other) => other !== item && other.split === item.split && other.dataset_id === item.dataset_id &&
    other.baselines?.some((baseline) => baseline.model_id === item.model_id));
}

function caseName(item: EvaluationArtifact, target: string, horizon?: number | null) {
  if (item.experiment === "RQ1") return `${targets[target] ?? target}, ${sets[item.split] ?? item.split}`;
  if (item.experiment === "RQ6") return "all trips";
  if (item.experiment === "RQ3") return "all vehicles together";
  const scheme = item.environment?.scheme;
  return `${horizon} min ahead${scheme ? ` (${scheme.replaceAll("-", "/")})` : ""}`;
}

const mae = (metrics: EvaluationArtifact["metrics"], target: string, horizon?: number | null) =>
  metrics.find((item) => item.metric === "MAE" && !item.group && item.target === target && (item.horizon_min ?? null) === (horizon ?? null))?.value;

const maeByType = (metrics: EvaluationArtifact["metrics"]) => {
  const types = metrics.filter((item) => item.metric === "MAE" && item.group?.startsWith("type:"));
  return types.length ? types.reduce((sum, item) => sum + item.value, 0) : undefined;
};

/** Each final model next to the baseline with the lowest error in the same test. Nothing is calculated across experiments. */
export function scoreboard(evaluations: EvaluationArtifact[]): Score[] {
  const scores: Score[] = [];
  const add = (item: EvaluationArtifact, name: string, unit: string, read: (metrics: EvaluationArtifact["metrics"]) => number | undefined) => {
    const model = read(item.metrics);
    const best = item.baselines.map((baseline) => ({ id: baseline.model_id, value: read(baseline.metrics) }))
      .filter((baseline): baseline is { id: string; value: number } => baseline.value !== undefined)
      .sort((a, b) => a.value - b.value)[0];
    if (model === undefined || !best || best.value <= 0) return;
    scores.push({ key: `${item.experiment} ${name}`, experiment: item.experiment, name, unit, label: item.label, model, baseline: best.value, baselineId: best.id });
  };
  for (const item of evaluations) {
    if (!item.metrics?.length || !item.baselines?.length || !isFinalTest(item, evaluations)) continue;
    if (item.experiment === "RQ3") add(item, "by vehicle type", "vehicles per 15 s and direction", maeByType);
    for (const metric of item.metrics) {
      if (metric.metric !== "MAE" || metric.group) continue;
      const unit = item.experiment === "RQ3" ? "vehicles per 15 s and direction" : item.experiment === "RQ5" ? "vehicles per 5 min" : metric.unit;
      add(item, caseName(item, metric.target, metric.horizon_min), unit, (metrics) => mae(metrics, metric.target, metric.horizon_min));
    }
  }
  const order = ["v1", "v2 in range", "v2 high demand"];
  const rank = (score: Score) => score.experiment === "RQ1" ? order.findIndex((set) => score.name.endsWith(set)) * 10 + ["speed", "delay", "journey"].findIndex((name) => score.name.startsWith(name))
    : (/70\/10\/20/.test(score.name) ? 100 : 0) + (Number.parseInt(score.name) || 0);
  return scores.sort((a, b) => a.experiment.localeCompare(b.experiment) || rank(a) - rank(b));
}
