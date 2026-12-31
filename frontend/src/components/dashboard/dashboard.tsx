"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";

import { DataLabelBadge } from "@/components/status/data-label-badge";
import { Card, CardContent } from "@/components/ui/card";
import type { DatasetManifest } from "@/lib/contracts/DatasetManifest";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import { pages } from "@/lib/navigation";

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
  const [datasetStatus, setDatasetStatus] = useState("checking");
  const [evaluationStatus, setEvaluationStatus] = useState("checking");
  useEffect(() => {
    const controller = new AbortController();
    readList<DatasetManifest>("/api/v1/datasets", controller.signal)
      .then((items) => { setDatasets(items); setDatasetStatus("available"); })
      .catch(() => { if (!controller.signal.aborted) setDatasetStatus("unavailable"); });
    readList<EvaluationArtifact>("/api/v1/evaluations", controller.signal)
      .then((items) => { setEvaluations(items); setEvaluationStatus("available"); })
      .catch(() => { if (!controller.signal.aborted) setEvaluationStatus("unavailable"); });
    return () => controller.abort();
  }, []);

  const gps = datasets?.find((item) => item.dataset_id === "porto-taxi-hourly-aggregates-2013-07-08-v1");
  const speed = datasets?.find((item) => item.dataset_id === "pems-bay-sr87-northbound-prepared-v1");
  const flow = datasets?.find((item) => item.dataset_id === "largest-ca-2019-v1");
  const cctv = datasets?.find((item) => item.dataset_id === "team-cctv-v1");
  const rq6 = evaluations?.find((item) => item.experiment === "RQ6" && item.split === "test");
  return <div className="space-y-8">
    <div><h1 className="text-3xl font-bold">TrafficTwin AI</h1><p className="mt-2 text-slate-600">Recorded sources, model evidence and separate traffic workspaces.</p></div>
    <p role="status">Datasets: {datasetStatus}; evaluations: {evaluationStatus}</p>
    <section aria-labelledby="modules-heading">
      <h2 id="modules-heading" className="mb-4 text-2xl font-semibold">Modules</h2>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {pages.filter((page) => page.href !== "/").map((page) => {
          const manifest = page.href === "/gps-sensors" ? gps : page.href === "/forecasting" ? speed : page.href === "/cctv" ? cctv : undefined;
          const evaluation = page.href === "/evaluation" ? rq6 : undefined;
          const documented = documentedSources[page.href];
          const source = manifest?.source_url ?? evaluation?.dataset_id ?? documented?.source ?? "Not available";
          const period = manifest?.period
            ? page.href === "/cctv"
              ? `${manifest.period.start_utc.replace("T", " ").slice(0, 19)} to ${manifest.period.end_utc.replace("T", " ").slice(0, 19)} UTC`
              : `${manifest.period.start_utc.slice(0, 10)} to ${manifest.period.end_utc.slice(0, 10)} UTC`
            : documented?.period ?? "Not available";
          const relevantStatus = page.href === "/evaluation" ? evaluationStatus : datasetStatus;
          const cardStatus = manifest ? "Dataset manifest available" : evaluation ? "Final test artifact available" : relevantStatus === "available" ? "No matching evidence loaded" : `Evidence ${relevantStatus}`;
          return <Card key={page.href}><CardContent className="space-y-3">
            <h3 className="font-semibold">{page.title}</h3>
            <p className="text-sm text-slate-600">{page.description}</p>
            {page.href !== "/about" && <>
              <p className="text-sm">Status: {cardStatus}</p>
              {page.href === "/forecasting" && <h4 className="font-medium">Speed — PEMS-BAY, SR-87 northbound</h4>}
              <p className="break-all text-sm">Source: {source}</p>
              <p className="text-sm">Period: {period}</p>
              <p className="text-sm">Label: {manifest ? <DataLabelBadge label={manifest.label} /> : evaluation ? <DataLabelBadge label={evaluation.label} /> : documented ? <DataLabelBadge label={documented.label} /> : "Not available"}</p>
              {page.href === "/forecasting" && <div className="space-y-1 border-t pt-3">
                <h4 className="font-medium">Flow — LargeST, SR-87 northbound, 2019</h4>
                <p className="text-sm">Status: {flow ? "Dataset manifest available" : datasetStatus === "available" ? "No matching evidence loaded" : `Evidence ${datasetStatus}`}</p>
                <p className="break-all text-sm">Source: {flow?.source_url ?? documentedFlow.source} (CC BY-NC 4.0)</p>
                <p className="text-sm">Period: {flow?.period ? `${flow.period.start_utc.slice(0, 10)} to ${flow.period.end_utc.slice(0, 10)} UTC` : documentedFlow.period}</p>
                <p className="text-sm">Label: <DataLabelBadge label={flow?.label ?? documentedFlow.label} /></p>
              </div>}
            </>}
            <Link className="inline-flex items-center gap-1 text-sm font-semibold text-blue-700" href={page.href}>Open page <ArrowRight aria-hidden="true" className="size-4" /></Link>
          </CardContent></Card>;
        })}
      </div>
    </section>
  </div>;
}
