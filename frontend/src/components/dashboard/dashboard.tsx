"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";

import { PageHeader } from "@/components/shell/page-header";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { Panel } from "@/components/ui/panel";
import { Scoreboard } from "@/components/evaluation/scoreboard";
import { scoreboard } from "@/components/evaluation/scoreboard-data";
import { getCalibration } from "@/lib/api/client";
import type { CalibrationResult } from "@/lib/contracts/CalibrationResult";
import type { DatasetManifest } from "@/lib/contracts/DatasetManifest";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import { pages } from "@/lib/navigation";
import { PlacePanels } from "./place-panels";

const documentedSources: Record<string, { source: string; period: string; label: "observed" | "synthetic" }> = {
  "/scenario": { source: "Project-generated six-node SUMO network and synthetic demand", period: "Simulation time only; no recorded period", label: "synthetic" },
  "/gps-sensors": { source: "UCI Porto taxi trajectories (CC BY 4.0)", period: "2013-07-01 to 2013-09-01 UTC", label: "observed" },
  "/forecasting": { source: "PEMS-BAY SR-87 northbound (CC BY 4.0)", period: "2017-01-01 to 2017-07-01 UTC", label: "observed" },
  "/cctv": { source: "Team-recorded Pettah road clips (not published)", period: "2026-12-28 02:36:06 to 02:43:52 UTC", label: "observed" },
};
const documentedFlow = { source: "LargeST, SR-87 northbound, 2019", period: "2019-01-01 to 2020-01-01 UTC", label: "observed" as const };

async function readList<T>(path: string, signal: AbortSignal): Promise<T[]> {
  const response = await fetch(path, { cache: "no-store", signal });
  if (!response.ok) throw new Error("Evidence service unavailable");
  const body: unknown = await response.json();
  if (!Array.isArray(body)) throw new Error("Unexpected evidence response");
  return body as T[];
}

export function Dashboard() {
  const [datasets, setDatasets] = useState<DatasetManifest[] | null>(null);
  const [evaluations, setEvaluations] = useState<EvaluationArtifact[] | null>(null);
  const [calibration, setCalibration] = useState<CalibrationResult | null>(null);
  const [datasetStatus, setDatasetStatus] = useState("checking");
  const [evaluationStatus, setEvaluationStatus] = useState("checking");
  const [calibrationStatus, setCalibrationStatus] = useState("checking");
  useEffect(() => {
    const controller = new AbortController();
    readList<DatasetManifest>("/api/v1/datasets", controller.signal)
      .then((items) => { setDatasets(items); setDatasetStatus("available"); })
      .catch(() => { if (!controller.signal.aborted) setDatasetStatus("unavailable"); });
    readList<EvaluationArtifact>("/api/v1/evaluations", controller.signal)
      .then((items) => { setEvaluations(items); setEvaluationStatus("available"); })
      .catch(() => { if (!controller.signal.aborted) setEvaluationStatus("unavailable"); });
    getCalibration(controller.signal)
      .then((result) => { setCalibration(result); setCalibrationStatus("available"); })
      .catch(() => { if (!controller.signal.aborted) setCalibrationStatus("unavailable"); });
    return () => controller.abort();
  }, []);

  const gps = datasets?.find((item) => item.dataset_id === "porto-taxi-hourly-aggregates-2013-07-08-v1");
  const speed = datasets?.find((item) => item.dataset_id === "pems-bay-sr87-northbound-prepared-v1");
  const flow = datasets?.find((item) => item.dataset_id === "largest-ca-2019-v1");
  const cctv = datasets?.find((item) => item.dataset_id === "team-cctv-v1");
  const evaluationNames = [...new Set(evaluations?.map((item) => item.experiment) ?? [])].sort();
  const evaluationLabels = [...new Set(evaluations?.map((item) => item.label) ?? [])];
  const datasetLabels = [...new Set(datasets?.map((item) => item.label) ?? [])];
  // The dashboard shows one of the two overlapping RQ2 splits. Model Evaluation has both.
  const scores = scoreboard(evaluations ?? []).filter((score) => !score.name.includes("70/10/20"));
  return <div className="space-y-5">
    <PageHeader title="TrafficTwin AI">
      Test a road closure, replay a forecast, or count vehicles in a video. The data comes from four places that are never mixed.
    </PageHeader>
    <PlacePanels evaluations={evaluations} evaluationsDone={evaluationStatus !== "checking"} />
    <Panel title="Do our models beat a simple method?" bodyClassName="p-0"
      aside={<Link className="inline-flex items-center gap-1 font-bold text-link hover:underline" href="/evaluation">All results <ArrowRight aria-hidden="true" className="size-3.5" /></Link>}>
      {scores.length ? <>
        <p className="max-w-4xl px-5 pb-2 pt-4 text-sm text-muted">Mean absolute error on test data that the models never saw. Green bars end before the line, so the model was better. Orange bars pass it, so the simple method was better. Do not compare the experiments with each other.</p>
        <Scoreboard scores={scores} />
      </> : <p className="p-5 text-sm text-muted">{evaluationStatus === "checking" ? "Loading…" : "No saved test results are available on this computer."}</p>}
    </Panel>
    <section aria-labelledby="modules-heading" className="panel">
      <div className="panel-head"><h2 id="modules-heading" className="text-base font-bold">Pages and their data</h2>
        <p role="status" className="ml-auto text-sm text-muted">Datasets: {datasetStatus}; evaluations: {evaluationStatus}</p></div>
      <ul>
        {pages.filter((page) => page.href !== "/").map((page) => {
          const manifest = page.href === "/gps-sensors" ? gps : page.href === "/forecasting" ? speed : page.href === "/cctv" ? cctv : undefined;
          const documented = documentedSources[page.href];
          const source = page.href === "/calibration" ? "SR-87 SUMO simulation and LargeST station counts (CC BY-NC 4.0)"
            : page.href === "/datasets" ? "Versioned manifests from separate project workspaces"
            : page.href === "/evaluation" ? evaluationNames.length ? `Saved ${evaluationNames.join(", ")} evaluation artifacts` : "Saved model evaluations across separate workspaces"
            : manifest?.source_url ?? documented?.source ?? "Not available";
          const period = page.href === "/calibration" && calibration
            ? `${calibration.holdout_window.start_utc.slice(0, 10)} to ${calibration.holdout_window.end_utc.slice(0, 10)} UTC (holdout)`
            : page.href === "/calibration" ? "See the saved calibration result"
            : page.href === "/datasets" ? "Varies by dataset"
            : page.href === "/evaluation" ? "Varies by evaluation"
            : manifest?.period
            ? page.href === "/cctv"
              ? `${manifest.period.start_utc.replace("T", " ").slice(0, 19)} to ${manifest.period.end_utc.replace("T", " ").slice(0, 19)} UTC`
              : `${manifest.period.start_utc.slice(0, 10)} to ${manifest.period.end_utc.slice(0, 10)} UTC`
            : documented?.period ?? "Not available";
          const relevantStatus = page.href === "/calibration" ? calibrationStatus : page.href === "/evaluation" ? evaluationStatus : datasetStatus;
          const cardStatus = relevantStatus !== "available" ? `Evidence ${relevantStatus}`
            : page.href === "/calibration" ? "Saved calibration result available"
            : page.href === "/datasets" ? datasets?.length ? `${datasets.length} dataset manifests available` : "No dataset manifests loaded"
            : page.href === "/evaluation" ? evaluations?.length ? `${evaluations.length} saved evaluations available` : "No saved evaluations loaded"
            : manifest ? "Dataset manifest available" : documented ? "Documented source; manifest unavailable" : "No matching evidence loaded";
          return <li key={page.href} data-slot="module" className="grid gap-x-6 gap-y-2 border-t border-line px-5 py-4 first:border-t-0 lg:grid-cols-[17rem_minmax(0,1fr)_6rem]">
            <div className="flex gap-3">
              <page.icon aria-hidden="true" className="mt-0.5 size-[1.125rem] shrink-0 text-link" />
              <div><h3 className="font-bold leading-snug">{page.title}</h3><p className="text-sm text-muted">{page.description}</p></div>
            </div>
            <div className="min-w-0 space-y-3 text-sm">
              {page.href === "/about" ? <p className="text-muted">Model cards, method, team and limits</p> : <div className="space-y-0.5">
                {page.href === "/forecasting" && <h4 className="font-bold">Speed — PEMS-BAY, SR-87 northbound</h4>}
                <p className="break-words [overflow-wrap:anywhere]">Source: {source}</p>
                <p className="flex flex-wrap gap-x-6 text-muted"><span>Period: {period}</span><span>Status: {cardStatus}</span></p>
                <p className="flex flex-wrap items-center gap-1.5 pt-1">{page.href === "/calibration" ? calibration ? <><DataLabelBadge label={calibration.label} /> SUMO <DataLabelBadge label={calibration.data_label} /> LargeST</> : "Label: see the saved calibration result"
                  : page.href === "/datasets" ? datasetLabels.length ? datasetLabels.map((label) => <DataLabelBadge key={label} label={label} />) : "Label: varies by dataset"
                  : page.href === "/evaluation" ? evaluationLabels.length ? evaluationLabels.map((label) => <DataLabelBadge key={label} label={label} />) : "Label: varies by evaluation"
                  : manifest ? <DataLabelBadge label={manifest.label} /> : documented ? <DataLabelBadge label={documented.label} /> : "Label: not available"}</p>
              </div>}
              {page.href === "/forecasting" && <div className="space-y-0.5">
                <h4 className="font-bold">Flow — LargeST, SR-87 northbound, 2019</h4>
                <p className="[overflow-wrap:anywhere]">Source: {flow?.source_url ?? documentedFlow.source} (CC BY-NC 4.0)</p>
                <p className="flex flex-wrap gap-x-6 text-muted"><span>Period: {flow?.period ? `${flow.period.start_utc.slice(0, 10)} to ${flow.period.end_utc.slice(0, 10)} UTC` : documentedFlow.period}</span><span>Status: {flow ? "Dataset manifest available" : datasetStatus === "available" ? "No matching evidence loaded" : `Evidence ${datasetStatus}`}</span></p>
                <p className="pt-1"><DataLabelBadge label={flow?.label ?? documentedFlow.label} /></p>
              </div>}
            </div>
            <Link className="inline-flex items-center gap-1 self-start text-sm font-bold text-link hover:underline" href={page.href}>Open page <ArrowRight aria-hidden="true" className="size-3.5" /></Link>
          </li>;
        })}
      </ul>
    </section>
  </div>;
}
