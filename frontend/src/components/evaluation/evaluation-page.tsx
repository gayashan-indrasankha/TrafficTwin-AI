"use client";

import { useEffect, useState } from "react";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { EmptyState, ErrorState, LoadingState } from "@/components/status/feedback";
import { getEvaluations } from "@/lib/api/client";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import { comparisonRows, diagnostics, evaluationChoices, experimentNames, experiments } from "./evaluation-data";
import { EvaluationPlots } from "./evaluation-plots";

const repository = "https://github.com/gayashan-indrasankha/TrafficTwin-AI/blob/main/docs/research/";
const cards = { RQ2: "RQ2_MODEL_CARD.md", RQ3: "RQ3_MODEL_CARD.md", RQ5: "RQ5_MODEL_CARD.md", RQ6: "RQ6_MODEL_CARD.md" };

function Result({ artifact }: { artifact: EvaluationArtifact }) {
  const [group, setGroup] = useState("");
  const rows = comparisonRows(artifact);
  const groups = [...new Set(rows.flatMap((r) => r.metric.group ? [r.metric.group] : []))].sort();
  const plots = diagnostics(artifact);
  return <div className="space-y-4">
    <p className="break-words"><DataLabelBadge label={artifact.label} /> Dataset: {artifact.dataset_id} · Split: {artifact.split} · Model: {artifact.model_id}</p>
    <p className="break-words">Workspace: {artifact.environment.workspace ?? "Not recorded"} · Scheme: {artifact.environment.scheme ?? "Not recorded"}</p>
    <label className="grid min-w-0 max-w-lg gap-1">Metric group
      <select className="min-w-0 max-w-full rounded border p-2" value={group} onChange={(e) => setGroup(e.target.value)}>
        <option value="">Overall</option><option value="*">All groups</option>
        {groups.map((g) => <option key={g} value={g}>{g}</option>)}
      </select>
    </label>
    <p><DataLabelBadge label={artifact.label} /> Baseline vs model. Missing comparisons are unavailable, never zero. Values are shown to six significant figures; R² can be negative. Compare within the same dataset, split and dimensions.</p>
    <div className="overflow-x-auto"><table className="w-full text-left text-sm">
      <caption className="sr-only">Baseline vs model metrics</caption>
      <thead><tr>{["Target", "Metric", "Unit", "Horizon (min)", "Group", `Model: ${artifact.model_id}`, ...artifact.baselines.map((b) => `Baseline: ${b.model_id}`)].map((name, i) => <th className="border-b p-2" scope="col" key={i}>{name}</th>)}</tr></thead>
      <tbody>{rows.filter((r) => group === "*" || (r.metric.group ?? "") === group).map(({ key, metric, values }) => <tr key={key}>
        <th className="p-2" scope="row">{metric.target}</th><td className="p-2">{metric.metric}</td><td className="p-2">{metric.unit}</td>
        <td className="p-2">{metric.horizon_min ?? "Not applicable"}</td><td className="p-2">{metric.group ?? "Overall"}</td>
        {values.map((value, i) => <td className="p-2" key={i}>{value === null ? "Unavailable" : Number(value.toPrecision(6)).toString()}</td>)}
      </tr>)}</tbody>
    </table></div>
    {!rows.some((r) => group === "*" || (r.metric.group ?? "") === group) && <p>No metrics recorded for this group. Select All groups to inspect available results.</p>}
    <h3 className="font-semibold">Predicted vs actual and residual plots</h3>
    {plots.length ? plots.map((p, i) => <EvaluationPlots key={i} diagnostic={p} label={artifact.label} />) :
      <p>Plots unavailable: no valid saved diagnostic pairs in this artifact. Aggregate metrics cannot reconstruct predicted-vs-actual or residual plots. No model evaluation is run by this page.</p>}
    <h3 className="font-semibold">Limitations</h3>
    {artifact.limitations.length ? <ul className="list-disc space-y-1 pl-6">{artifact.limitations.map((limit, i) => <li key={i}>{limit}</li>)}</ul> : <p>No limitations recorded; this does not establish unrestricted use.</p>}
    <details><summary>Recorded environment and provenance</summary><dl className="space-y-2 text-sm">
      {Object.entries(artifact.environment).filter(([key]) => key !== "diagnostic_points").map(([key, value]) => <div className="break-words" key={key}><dt className="font-semibold">{key}</dt><dd className="whitespace-pre-wrap">{value}</dd></div>)}
    </dl></details>
  </div>;
}

function Experiment({ rq, artifacts }: { rq: typeof experiments[number]; artifacts: EvaluationArtifact[] }) {
  const [selection, setSelection] = useState(0);
  const choices = evaluationChoices(artifacts);
  const artifact = choices[selection]?.artifact;
  return <section aria-label={`${rq} evaluations`} className="min-w-0 space-y-4 rounded-xl border bg-white p-4">
    <h2 className="text-xl font-semibold">{rq} · {experimentNames[rq]}</h2>
    {rq in cards ? <a className="text-blue-700 underline" href={repository + cards[rq as keyof typeof cards]}>{rq} model card</a> : <p>RQ1 model card not available yet.</p>}
    {!artifacts.length ? <p>No saved evaluations for {rq}.</p> : <>
      <label className="grid min-w-0 gap-1">{rq} evaluation record
        <select className="w-full min-w-0 max-w-full rounded border p-2" value={selection} onChange={(e) => setSelection(Number(e.target.value))}>
          {choices.map((choice, i) => <option key={i} value={i}>{choice.text}</option>)}
        </select>
      </label>
      {artifact && <Result key={selection} artifact={artifact} />}
    </>}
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
  return <div className="space-y-6">
    <header><h1 className="text-3xl font-bold">Model Evaluation</h1><p>Saved results against their baselines. Workspaces, datasets and splits are kept separate; this page performs no training or scoring.</p></header>
    <p>RQ2 warning: the two split schemes overlap and are not independent confirmations. Their validation choices must remain separate.</p>
    {error && <ErrorState message={error} />}
    {!artifacts && !error && <LoadingState message="Loading saved evaluations…" />}
    {artifacts?.length === 0 && <EmptyState title="No saved evaluations" description="No valid evaluation artifacts were found. No example results are substituted." />}
    {artifacts && experiments.map((rq) => <Experiment key={rq} rq={rq} artifacts={artifacts.filter((a) => a.experiment === rq)} />)}
  </div>;
}
