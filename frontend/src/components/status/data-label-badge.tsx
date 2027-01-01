import type { ForecastResult } from "@/lib/contracts/ForecastResult";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import { Badge } from "@/components/ui/badge";

export type DataLabel = JobStatus["label"] | ForecastResult["label"];

const labels: Record<DataLabel, { text: string; meaning: string; color: string; onDark: string }> = {
  observed: { text: "Observed", meaning: "on a real road", color: "var(--observed)", onDark: "#2fa37f" },
  simulated: { text: "Simulated", meaning: "by SUMO", color: "var(--simulated)", onDark: "#a184ec" },
  ml_estimate: { text: "ML estimate", meaning: "by a trained model", color: "var(--ml-estimate)", onDark: "#c98324" },
  forecast_replay: { text: "Forecast replay", meaning: "of a past time", color: "var(--forecast-replay)", onDark: "#5b93f0" },
  synthetic: { text: "Synthetic", meaning: "invented input", color: "var(--synthetic)", onDark: "#8a9a95" },
};

export const dataLabels = Object.entries(labels).map(([id, label]) => ({ id, ...label }));
export const labelColor = (label: DataLabel) => labels[label].color;

export function DataLabelBadge({ label }: { label: DataLabel }) {
  const { text, color } = labels[label];
  return (
    <Badge style={{ background: `color-mix(in srgb, ${color} 13%, var(--surface))` }}>
      <span aria-hidden="true" className="size-2 rounded-[1px]" style={{ background: color }} />{text}
    </Badge>
  );
}
