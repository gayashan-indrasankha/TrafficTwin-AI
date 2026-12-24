import type { ForecastResult } from "@/lib/contracts/ForecastResult";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import { Badge } from "@/components/ui/badge";

export type DataLabel = JobStatus["label"] | ForecastResult["label"];

const labels: Record<DataLabel, { text: string; classes: string }> = {
  observed: { text: "Observed", classes: "bg-emerald-100 text-emerald-900" },
  simulated: { text: "Simulated", classes: "bg-violet-100 text-violet-900" },
  ml_estimate: { text: "ML estimate", classes: "bg-amber-100 text-amber-950" },
  forecast_replay: { text: "Forecast replay", classes: "bg-sky-100 text-sky-900" },
  synthetic: { text: "Synthetic", classes: "bg-slate-200 text-slate-900" },
};

export function DataLabelBadge({ label }: { label: DataLabel }) {
  const item = labels[label];
  return <Badge className={item.classes}>{item.text}</Badge>;
}
