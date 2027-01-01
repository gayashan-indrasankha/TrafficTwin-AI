"use client";

import { useEffect, useState } from "react";
import { PageHeader } from "@/components/shell/page-header";
import { DataLabelBadge, labelColor } from "@/components/status/data-label-badge";
import { EmptyState, ErrorState, LoadingState } from "@/components/status/feedback";
import { getEvaluations } from "@/lib/api/client";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import { comparisonRows, diagnostics, evaluationChoices, experimentNames, experiments } from "./evaluation-data";
import { EvaluationPlots } from "./evaluation-plots";
import { Panel } from "@/components/ui/panel";
import { Scoreboard } from "./scoreboard";
import { scoreboard } from "./scoreboard-data";

const repository = "https://github.com/gayashan-indrasankha/TrafficTwin-AI/blob/main/docs/research/";
const cards = { RQ1: "RQ1_MODEL_CARD.md", RQ2: "RQ2_MODEL_CARD.md", RQ3: "RQ3_MODEL_CARD.md", RQ5: "RQ5_MODEL_CARD.md", RQ6: "RQ6_MODEL_CARD.md" };

const shown = (value: number) => Number(value.toPrecision(4)).toLocaleString("en-US", { maximumFractionDigits: 4 });

/** The overall MAE of the model and of each baseline, one group of bars for each target and horizon. */
function ErrorBars({ artifact, rows }: { artifact: EvaluationArtifact; rows: ReturnType<typeof comparisonRows> }) {
  const groups = rows.filter((row) => row.metric.metric === "MAE" && !row.metric.group && row.values.some((value) => value !== null));
  if (!groups.length || !artifact.baselines.length) return null;
  const names = [artifact.model_id, ...artifact.baselines.map((item) => item.model_id)];
  return <div className={groups.length > 1 ? "grid gap-6 lg:grid-cols-3" : "max-w-2xl"}>
    {groups.map(({ key, metric, values }) => {
      const most = Math.max(...values.map((value) => value ?? 0), Number.EPSILON);
      return <div key={key}>
        <p className="mb-2 text-sm font-bold">Mean absolute error, {metric.unit}{metric.horizon_min ? <span className="font-medium text-muted"> ({metric.horizon_min} min ahead)</span> : null}</p>
        <ul className="space-y-2">{values.map((value, i) => <li key={i} className="text-[0.8125rem]">
          <span className="flex justify-between gap-3"><span className={`min-w-0 truncate ${i ? "text-muted" : "font-bold"}`} title={names[i]}>{names[i]}</span><span className="font-bold tabular-nums">{value === null ? "Not saved" : shown(value)}</span></span>
          <span aria-hidden="true" className="mt-0.5 block h-2.5 rounded-[1px] bg-sunken">{value !== null && <span className="block h-full rounded-[1px]" style={{ width: `${(100 * value) / most}%`, background: i ? "color-mix(in srgb, var(--synthetic) 55%, var(--surface))" : labelColor(artifact.label) }} />}</span>
        </li>)}</ul>
      </div>;
    })}
  </div>;
}

function Result({ artifact }: { artifact: EvaluationArtifact }) {
  const [group, setGroup] = useState("");
  const rows = comparisonRows(artifact);
  const groups = [...new Set(rows.flatMap((r) => r.metric.group ? [r.metric.group] : []))].sort();
  const plots = diagnostics(artifact);
  return <div className="space-y-6">
    <dl className="flex flex-wrap gap-x-8 gap-y-2 text-sm">
      <div className="flex items-center"><dt className="sr-only">Label</dt><dd><DataLabelBadge label={artifact.label} /></dd></div>
      <div className="break-words"><dt className="sr-only">Record</dt><dd>Dataset: {artifact.dataset_id} · Split: {artifact.split} · Model: {artifact.model_id}</dd></div>
      <div className="break-words text-muted"><dt className="sr-only">Origin</dt><dd>Workspace: {artifact.environment.workspace ?? "Not recorded"} · Scheme: {artifact.environment.scheme ?? "Not recorded"}</dd></div>
    </dl>
    <ErrorBars artifact={artifact} rows={rows} />
    <div>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h3 className="font-bold">All saved metrics</h3>
        <label className="w-full max-w-xs text-sm font-semibold">Metric group
          <select className="control mt-1 font-normal" value={group} onChange={(e) => setGroup(e.target.value)}>
            <option value="">Overall</option><option value="*">All groups</option>
            {groups.map((g) => <option key={g} value={g}>{g}</option>)}
          </select>
        </label>
      </div>
      <div className="-mx-5 mt-3 max-h-[32rem] overflow-auto border-y border-line" tabIndex={0} role="group" aria-label={`${artifact.experiment} metrics table`}><table className="data-table">
        <caption className="sr-only">Baseline vs model metrics</caption>
        <thead className="sticky top-0 z-10 bg-surface"><tr>{["Target", "Metric", "Unit", "Horizon (min)", "Group", `Model: ${artifact.model_id}`, ...artifact.baselines.map((b) => `Baseline: ${b.model_id}`)].map((name, i) => <th className={i > 4 ? "num !whitespace-normal [overflow-wrap:anywhere]" : ""} scope="col" key={i}>{name}</th>)}</tr></thead>
        <tbody>{rows.filter((r) => group === "*" || (r.metric.group ?? "") === group).map(({ key, metric, values }) => <tr key={key}>
          <th scope="row">{metric.target}</th><td>{metric.metric}</td><td>{metric.unit}</td>
          <td className={metric.horizon_min ? "" : "text-muted"}>{metric.horizon_min ?? "Not applicable"}</td><td>{metric.group ?? "Overall"}</td>
          {values.map((value, i) => <td className={`num ${i ? "" : "!font-bold"} ${value === null ? "text-muted" : ""}`} key={i}>{value === null ? "Unavailable" : Number(value.toPrecision(6)).toString()}</td>)}
        </tr>)}</tbody>
      </table></div>
      {!rows.some((r) => group === "*" || (r.metric.group ?? "") === group) && <p className="mt-3 text-sm">No metrics recorded for this group. Select All groups to inspect available results.</p>}
      <p className="mt-3 text-[0.8125rem] text-muted">Missing comparisons are unavailable, never zero. Values are shown to six significant figures; R² can be negative. Compare within the same dataset, split and dimensions.</p>
    </div>
    <div className="space-y-3">
      <h3 className="font-bold">Predicted vs actual and residual plots</h3>
      {plots.length ? plots.map((p, i) => <EvaluationPlots key={i} diagnostic={p} label={artifact.label} />) :
        <p className="max-w-4xl text-sm text-muted">Plots unavailable: no valid saved diagnostic pairs in this artifact. Aggregate metrics cannot reconstruct predicted-vs-actual or residual plots. No model evaluation is run by this page.</p>}
    </div>
    <div>
      <h3 className="font-bold">Limitations</h3>
      {artifact.limitations.length ? <ul className="mt-2 max-w-4xl list-disc space-y-1 pl-5 text-sm marker:text-line-strong">{artifact.limitations.map((limit, i) => <li key={i}>{limit}</li>)}</ul> : <p className="text-sm">No limitations recorded; this does not establish unrestricted use.</p>}
    </div>
    <details className="text-sm"><summary className="w-fit font-bold text-link">Recorded environment and provenance</summary><dl className="mt-3 grid gap-x-8 gap-y-2 rounded-control bg-sunken p-4 md:grid-cols-2">
      {Object.entries(artifact.environment).filter(([key]) => key !== "diagnostic_points").map(([key, value]) => <div className="min-w-0 break-words" key={key}><dt className="text-muted">{key}</dt><dd className="whitespace-pre-wrap [overflow-wrap:anywhere]">{value}</dd></div>)}
    </dl></details>
  </div>;
}

function Experiment({ rq, artifacts }: { rq: typeof experiments[number]; artifacts: EvaluationArtifact[] }) {
  const [selection, setSelection] = useState(0);
  const choices = evaluationChoices(artifacts);
  const artifact = choices[selection]?.artifact;
  return <section id={rq} aria-label={`${rq} evaluations`} className="panel">
    <div className="panel-head"><h2 className="text-base font-bold">{rq} · {experimentNames[rq]}</h2><span className="text-sm text-muted">{artifacts.length} saved</span>
      <a className="link ml-auto text-sm" href={repository + cards[rq]}>{rq} model card</a></div>
    <div className="space-y-5 p-5">
      {!artifacts.length ? <p className="text-sm text-muted">No saved evaluations for {rq}.</p> : <>
        <label className="block text-sm font-semibold">{rq} evaluation record
          <select className="control mt-1.5 font-normal" value={selection} onChange={(e) => setSelection(Number(e.target.value))}>
            {choices.map((choice, i) => <option key={i} value={i}>{choice.text}</option>)}
          </select>
        </label>
        {artifact && <Result key={selection} artifact={artifact} />}
      </>}
    </div>
  </section>;
}

export function EvaluationPage() {
  const [artifacts, setArtifacts] = useState<EvaluationArtifact[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    getEvaluations(controller.signal).then((data) => { if (!controller.signal.aborted) setArtifacts(data); })
      .catch((issue) => { if (!controller.signal.aborted) setError(issue instanceof Error ? issue.message : "Evaluations unavailable"); });
    return () => controller.abort();
  }, []);
  const scores = scoreboard(artifacts ?? []);
  return <div className="space-y-5">
    <PageHeader title="Model Evaluation">
      Saved results of every experiment next to simple baselines. Workspaces, datasets and splits are kept separate; this page performs no training or scoring.
    </PageHeader>
    {error && <ErrorState message={error} />}
    {!artifacts && !error && <LoadingState message="Loading saved evaluations…" />}
    {artifacts?.length === 0 && <EmptyState title="No saved evaluations" description="No valid evaluation artifacts were found. No example results are substituted." />}
    {scores.length > 1 && <Panel title="Final tests at a glance" bodyClassName="p-0">
      <p className="max-w-4xl px-5 pb-2 pt-4 text-sm text-muted">Mean absolute error on test data. A bar that ends before the line means less error than the best baseline. Compare only inside one row, because the experiments have different units, places and tasks.</p>
      <Scoreboard scores={scores} />
    </Panel>}
    {!!artifacts?.length && <nav aria-label="Experiments" className="sticky top-14 z-20 -mx-4 flex gap-1 overflow-x-auto border-b border-line bg-canvas px-4 py-2 sm:-mx-8 sm:px-8">
      {experiments.map((rq) => <a key={rq} href={`#${rq}`} className="whitespace-nowrap rounded-control px-3 py-1.5 text-sm font-bold hover:bg-surface"><span className="text-link">{rq}</span> <span className="max-md:sr-only">{experimentNames[rq]}</span></a>)}
    </nav>}
    {!!artifacts?.length && <p className="text-sm text-muted">RQ2 warning: the two split schemes overlap and are not independent confirmations. Their validation choices must remain separate.</p>}
    {artifacts && artifacts.length > 0 && experiments.map((rq) => <Experiment key={rq} rq={rq} artifacts={artifacts.filter((a) => a.experiment === rq)} />)}
  </div>;
}
