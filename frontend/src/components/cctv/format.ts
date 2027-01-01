import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";

/** One dark panel of the CCTV page. */
export const panel = "space-y-4 rounded-2xl border border-slate-800 bg-[#0f1b2d] p-5";

export const tooltipStyle = {
  contentStyle: { background: "#0a1322", border: "1px solid #334155", borderRadius: 8, color: "#f1f5f9" },
  itemStyle: { color: "#f1f5f9" }, cursor: { fill: "#1e293b", opacity: 0.5 },
};

/** Seconds in the clip as minutes and seconds, for example 90 -> "1:30". */
export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

export const words = (id: string) => id.replaceAll("_", " ").replaceAll("-", " ");

const names: Record<string, string> = {
  "rf-detr-nano-coco": "Default Nano",
  "rf-detr-small-coco": "Tuned Small",
  "rf-detr-nano-default": "Default Nano",
  "rf-detr-small-default": "Default Small",
  "rf-detr-small-tuned": "Tuned Small",
  "rf-detr-nano-pettah-A": "Fine-tuned Nano",
};

export const versionName = (modelId: string) => names[modelId] ?? modelId;

export type CountRow = { start_s: number; end_s: number; zone_id: string; direction: string; counts: Record<string, number>; total: number };

/** One row per interval, line and direction. A direction that nobody used in the whole section is left out. */
export function countTable(counts: VideoAnalysis["counts"]): { classes: string[]; rows: CountRow[] } {
  const classes = [...new Set(counts.map((item) => item.class))];
  const rows = new Map<string, CountRow>();
  const used = new Set<string>();
  for (const item of counts) {
    const route = `${item.zone_id} ${item.direction}`;
    const key = `${item.start_s} ${route}`;
    const row = rows.get(key) ?? {
      start_s: item.start_s, end_s: item.start_s + item.interval_s, zone_id: item.zone_id, direction: item.direction, counts: {}, total: 0,
    };
    row.counts[item.class] = (row.counts[item.class] ?? 0) + item.count;
    row.total += item.count;
    if (item.count) used.add(route);
    rows.set(key, row);
  }
  return { classes, rows: [...rows.values()].filter((row) => used.has(`${row.zone_id} ${row.direction}`)) };
}

/** Totals of one analysis by type, by line and direction, and by interval. Unused directions are left out. */
export function countSummary(counts: VideoAnalysis["counts"]) {
  const { classes, rows } = countTable(counts);
  const types = classes.map((kind) => ({ kind, count: rows.reduce((sum, row) => sum + (row.counts[kind] ?? 0), 0) }));
  const routes = new Map<string, { zone_id: string; direction: string; count: number }>();
  for (const row of rows) {
    const key = `${row.zone_id} ${row.direction}`;
    const route = routes.get(key) ?? { zone_id: row.zone_id, direction: row.direction, count: 0 };
    route.count += row.total;
    routes.set(key, route);
  }
  // Built from all counts, so an interval without any vehicle stays visible as 0.
  const intervals = new Map<number, { start_s: number; end_s: number; counts: Record<string, number>; total: number }>();
  for (const item of counts) {
    const part = intervals.get(item.start_s) ?? { start_s: item.start_s, end_s: item.start_s + item.interval_s, counts: {}, total: 0 };
    part.counts[item.class] = (part.counts[item.class] ?? 0) + item.count;
    part.total += item.count;
    intervals.set(item.start_s, part);
  }
  return {
    total: types.reduce((sum, item) => sum + item.count, 0), types, routes: [...routes.values()],
    intervals: [...intervals.values()].sort((a, b) => a.start_s - b.start_s),
  };
}

type Metric = EvaluationArtifact["metrics"][number];

const find = (metrics: Metric[], metric: string, group?: string) =>
  metrics.find((item) => item.target === "vehicle_count" && item.metric === metric && item.group === group)?.value ?? null;

/** The four numbers of the final test for one model version. A missing number stays missing. */
export function finalScores(modelId: string, metrics: Metric[]) {
  const byType = metrics.filter((item) => item.target === "vehicle_count" && item.metric === "MAE" && item.group?.startsWith("type:"));
  return {
    name: versionName(modelId),
    maeByType: byType.length ? byType.reduce((sum, item) => sum + item.value, 0) : null,
    mae: find(metrics, "MAE"),
    detected: find(metrics, "detector_total"),
    relativeError: find(metrics, "relative_error"),
  };
}
