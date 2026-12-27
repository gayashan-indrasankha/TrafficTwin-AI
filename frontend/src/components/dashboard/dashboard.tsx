"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";

import { DataLabelBadge } from "@/components/status/data-label-badge";
import { Card, CardContent } from "@/components/ui/card";
import type { DatasetManifest } from "@/lib/contracts/DatasetManifest";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import { pages } from "@/lib/navigation";

type Evidence = { datasets: DatasetManifest[]; evaluations: EvaluationArtifact[] };
const documentedSources: Record<string, { source: string; period: string; label: "observed" }> = {
  "/gps-sensors": { source: "UCI Porto taxi trajectories (CC BY 4.0)", period: "2013-07-01 to 2013-09-01 UTC", label: "observed" },
  "/forecasting": { source: "PEMS-BAY SR-87 northbound (CC BY 4.0)", period: "2017-01-01 to 2017-07-01 UTC", label: "observed" },
};

async function readList<T>(path: string, signal: AbortSignal): Promise<T[]> {
  const response = await fetch(path, { cache: "no-store", signal });
  if (!response.ok) throw new Error("Evidence service unavailable");
  const body: unknown = await response.json();
  if (!Array.isArray(body)) throw new Error("Unexpected evidence response");
  return body as T[];
}

export function Dashboard() {
  const [evidence, setEvidence] = useState<Evidence | null>(null);
  const [status, setStatus] = useState("Checking evidence");
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      readList<DatasetManifest>("/api/v1/datasets", controller.signal),
      readList<EvaluationArtifact>("/api/v1/evaluations", controller.signal),
    ]).then(([datasets, evaluations]) => {
      setEvidence({ datasets, evaluations }); setStatus("Evidence checked");
    }).catch(() => { if (!controller.signal.aborted) setStatus("Evidence unavailable"); });
    return () => controller.abort();
  }, []);

  const gps = evidence?.datasets.find((item) => item.dataset_id === "porto-taxi-hourly-aggregates-2013-07-08-v1");
  const speed = evidence?.datasets.find((item) => item.dataset_id === "pems-bay-sr87-northbound-prepared-v1");
  const rq6 = evidence?.evaluations.find((item) => item.experiment === "RQ6" && item.split === "test");
  return <div className="space-y-8">
    <div><h1 className="text-3xl font-bold">TrafficTwin AI</h1><p className="mt-2 text-slate-600">Recorded sources, model evidence and separate traffic workspaces.</p></div>
    <p role="status">{status}</p>
    <section aria-labelledby="modules-heading">
      <h2 id="modules-heading" className="mb-4 text-2xl font-semibold">Modules</h2>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {pages.filter((page) => page.href !== "/").map((page) => {
          const manifest = page.href === "/gps-sensors" ? gps : page.href === "/forecasting" ? speed : undefined;
          const evaluation = page.href === "/evaluation" ? rq6 : undefined;
          const documented = documentedSources[page.href];
          const source = manifest?.source_url ?? evaluation?.dataset_id ?? documented?.source ?? "Not available";
          const period = manifest?.period ? `${manifest.period.start_utc.slice(0, 10)} to ${manifest.period.end_utc.slice(0, 10)} UTC` : documented?.period ?? "Not available";
          const cardStatus = manifest ? "Dataset manifest available" : evaluation ? "Final test artifact available" : evidence ? "No matching evidence loaded" : status;
          return <Card key={page.href}><CardContent className="space-y-3">
            <h3 className="font-semibold">{page.title}</h3>
            <p className="text-sm text-slate-600">{page.description}</p>
            <p className="text-sm">Status: {cardStatus}</p>
            <p className="break-all text-sm">Source: {source}</p>
            <p className="text-sm">Period: {period}</p>
            <p className="text-sm">Label: {manifest ? <DataLabelBadge label={manifest.label} /> : evaluation ? <DataLabelBadge label={evaluation.label} /> : documented ? <DataLabelBadge label={documented.label} /> : "Not available"}</p>
            <Link className="inline-flex items-center gap-1 text-sm font-semibold text-blue-700" href={page.href}>Open page <ArrowRight aria-hidden="true" className="size-4" /></Link>
          </CardContent></Card>;
        })}
      </div>
    </section>
  </div>;
}
