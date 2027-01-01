import { DataLabelBadge } from "@/components/status/data-label-badge";
import { experimentNames } from "./evaluation-data";
import type { Score } from "./scoreboard-data";

const scale = 130; // percent at the right end of a bar
const baselineNames: Record<string, string> = {
  piecewise: "interpolation", nearest: "nearest run", persistence: "no change", seasonal_week_utc: "same time last week",
  weekday_weekend_mean: "weekday or weekend mean", median_by_start_distance_range_baseline: "median by distance",
  "rf-detr-nano-default": "default Nano", "rf-detr-small-tuned": "tuned Small",
};
const digits = (value: number) => value.toFixed(value >= 100 ? 1 : 2);

function verdict(ratio: number) {
  const change = Math.round(Math.abs(ratio - 1) * 100);
  return change === 0 ? "Same error" : ratio < 1 ? `${change}% lower` : `${change}% higher`;
}

/** Test error of each final model as a share of its best simple baseline. Shorter bars are better. */
export function Scoreboard({ scores }: { scores: Score[] }) {
  const experiments = [...new Set(scores.map((score) => score.experiment))];
  return (
    <div className="overflow-x-auto">
      <table className="w-full md:min-w-[50rem] border-collapse text-sm tabular-nums">
        <caption className="sr-only">Test error of each final model and its best baseline</caption>
        <thead className="text-left text-muted">
          <tr>
            <th scope="col" className="py-2 pl-5 pr-3 font-semibold">Test</th>
            <th scope="col" className="w-[30%] py-2 md:w-[34%] font-semibold">
              <span className="relative block"><span className="max-md:sr-only">Model error</span><span className="max-md:hidden absolute whitespace-nowrap -translate-x-1/2" style={{ left: `${10000 / scale}%` }}>baseline = 100%</span></span>
            </th>
            <th scope="col" className="py-2 pl-4 text-right font-semibold max-md:hidden">Model</th>
            <th scope="col" className="py-2 pl-4 font-semibold max-md:hidden">Best baseline</th>
            <th scope="col" className="py-2 pl-3 pr-5 text-right font-semibold">Result</th>
          </tr>
        </thead>
        {experiments.map((experiment) => {
          const rows = scores.filter((score) => score.experiment === experiment);
          return (
            <tbody key={experiment} className="border-t border-line">
              <tr>
                <th scope="rowgroup" colSpan={5} className="px-5 pb-1 pt-3 text-left font-bold">
                  {experiment} · {experimentNames[experiment as keyof typeof experimentNames]} <span className="ml-1"><DataLabelBadge label={rows[0].label} /></span>
                </th>
              </tr>
              {rows.map((score, index) => {
                const ratio = score.model / score.baseline;
                const worse = Math.round(ratio * 100) > 100;
                return (
                  <tr key={score.key} className="hover:bg-sunken">
                    <th scope="row" className={`py-1.5 pl-5 pr-4 text-left md:whitespace-nowrap md:pr-5 font-medium ${index === rows.length - 1 ? "pb-3" : ""}`}><span className="inline-block first-letter:uppercase">{score.name}</span><span className="block text-xs font-normal text-muted md:hidden">{digits(score.model)}, baseline {digits(score.baseline)}</span></th>
                    <td className="relative py-1.5">
                      <div aria-hidden="true" className="h-3.5 rounded-[2px]" style={{ width: `${Math.min((100 * ratio * 100) / scale, 100)}%`, background: worse ? "var(--closed)" : "var(--brand)" }} />
                      <span aria-hidden="true" className="absolute inset-y-0 border-l-2 border-dashed border-ink/60" style={{ left: `${10000 / scale}%` }} />
                    </td>
                    <td className="whitespace-nowrap py-1.5 pl-4 text-right font-bold max-md:hidden">{digits(score.model)}</td>
                    <td className="py-1.5 pl-4 max-md:hidden"><span className="font-bold">{digits(score.baseline)}</span> <span className="text-muted">{score.unit}, {baselineNames[score.baselineId] ?? score.baselineId}</span></td>
                    <td className={`whitespace-nowrap py-1.5 pl-3 pr-5 text-right font-bold ${worse ? "text-closed-ink" : ""}`}>{verdict(ratio)}</td>
                  </tr>
                );
              })}
            </tbody>
          );
        })}
      </table>
    </div>
  );
}
