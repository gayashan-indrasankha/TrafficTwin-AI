"use client";

import { useEffect, useState } from "react";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { EmptyState, ErrorState, LoadingState } from "@/components/status/feedback";
import { getDataset, getDatasets, getDatasetSample } from "@/lib/api/client";
import type { DatasetManifest } from "@/lib/contracts/DatasetManifest";
import { fixturePreview, recordedCounts, webSource } from "./dataset-data";

function Manifest({ manifest, sample, sampleError, samplePending }: { manifest: DatasetManifest; sample: string | null; sampleError: string; samplePending: boolean }) {
  const preview = sample ? fixturePreview(sample) : null;
  const fields = [
    ["Dataset ID", manifest.dataset_id], ["Schema version", manifest.schema_version], ["Licence", manifest.licence],
    ["Geography", manifest.geography], ["Time zone", manifest.time_zone],
    ["Period start (UTC)", manifest.period?.start_utc ?? "Not recorded / not applicable"],
    ["Period end (UTC)", manifest.period?.end_utc ?? "Not recorded / not applicable"],
    ["Interval (seconds)", manifest.interval_s === null ? "Not recorded / not applicable" : String(manifest.interval_s)],
    ["Checksum", manifest.checksum],
  ];
  return <section aria-label="Dataset manifest" className="min-w-0 space-y-4 rounded-xl border bg-white p-4">
    <h2 className="break-words text-xl font-semibold">{manifest.dataset_id}</h2>
    <p><DataLabelBadge label={manifest.label} /> Recorded metadata for this dataset only. This is not a live feed.</p>
    <dl className="grid gap-3 sm:grid-cols-2">{fields.map(([key, value]) => <div key={key} className="min-w-0 break-words"><dt className="font-semibold">{key}</dt><dd>{value}</dd></div>)}
      <div className="min-w-0 break-words"><dt className="font-semibold">Source</dt><dd>{webSource(manifest.source_url) ?
        <a className="text-blue-700 underline" href={manifest.source_url}>{manifest.source_url}</a> : manifest.source_url}</dd></div>
    </dl>
    <h3 className="font-semibold">Splits and recorded counts</h3>
    <p><DataLabelBadge label={manifest.label} /> Counts below are explicitly recorded in the manifest, not calculated from date ranges. Different split schemes stay separate. Missing counts are unavailable, never zero.</p>
    <div className="overflow-x-auto"><table className="w-full text-left text-sm"><caption className="sr-only">Dataset split metadata</caption>
      <thead><tr><th scope="col" className="p-2">Split or note</th><th scope="col" className="p-2">Recorded description / boundaries</th><th scope="col" className="p-2">Recorded count</th></tr></thead>
      <tbody>{Object.entries(manifest.splits).map(([key, description]) => <tr key={key}><th scope="row" className="p-2">{key}</th><td className="min-w-48 break-words p-2">{description}</td><td className="p-2">{recordedCounts(description)}</td></tr>)}</tbody>
    </table></div>
    <h3 className="font-semibold">Sample rows</h3>
    {sampleError && <ErrorState message={sampleError} />}
    {samplePending ? <LoadingState message="Checking permitted sample…" /> : preview ? <>
      <p><DataLabelBadge label="synthetic" /> First five source-format fixture rows from data/fixtures/pems_bay_corridor_synthetic.csv. Speeds are mph; timestamps are Pacific local time. This is an invented test fixture, not a sample of observed PEMS-BAY. Source zeros and invalid values are retained for testing; blanks are Missing. No imputation or cleaning is performed here.</p>
      <div className="overflow-x-auto"><table className="w-full text-left text-sm"><caption className="sr-only">Synthetic fixture sample rows</caption>
        <thead><tr>{preview.columns.map((name) => <th scope="col" className="p-2" key={name}>{name}</th>)}</tr></thead>
        <tbody>{preview.rows.map((row, i) => <tr key={i}>{row.map((value, j) => <td className="whitespace-nowrap p-2" key={j}>{value ?? "Missing"}</td>)}</tr>)}</tbody>
      </table></div>
    </> : !sampleError && <p>No permitted sample available. Raw datasets and GPS trajectories are never exposed by this page.</p>}
    <h3 className="font-semibold">Limitations</h3>
    {manifest.limitations.length ? <ul className="list-disc space-y-2 pl-6">{manifest.limitations.map((limit, i) => <li className="break-words" key={i}>{limit}</li>)}</ul> : <p>No limitations recorded; this does not establish unrestricted use.</p>}
  </section>;
}

export function DatasetPage() {
  const [datasets, setDatasets] = useState<DatasetManifest[] | null>(null);
  const [id, setId] = useState("");
  const [manifest, setManifest] = useState<DatasetManifest | null>(null);
  const [sample, setSample] = useState<string | null>(null);
  const [sampleError, setSampleError] = useState("");
  const [samplePending, setSamplePending] = useState(true);
  const [error, setError] = useState("");
  const [listError, setListError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    getDatasets(controller.signal).then((data) => {
      if (!controller.signal.aborted) { setDatasets(data); setId(data[0]?.dataset_id ?? ""); }
    }).catch((issue) => { if (!controller.signal.aborted) setListError(issue instanceof Error ? issue.message : "Dataset list unavailable"); });
    return () => controller.abort();
  }, []);
  useEffect(() => {
    if (!id) return;
    const controller = new AbortController();
    getDataset(id, controller.signal).then((data) => { if (!controller.signal.aborted) setManifest(data); })
      .catch((issue) => { if (!controller.signal.aborted) setError(issue instanceof Error ? issue.message : "Manifest unavailable"); });
    getDatasetSample(id, controller.signal).then((data) => { if (!controller.signal.aborted) { setSample(data); setSamplePending(false); } })
      .catch((issue) => { if (!controller.signal.aborted) { setSampleError(issue instanceof Error ? issue.message : "Sample unavailable"); setSamplePending(false); } });
    return () => controller.abort();
  }, [id]);
  function select(value: string) { if (value === id) return; setManifest(null); setSample(null); setSamplePending(true); setError(""); setSampleError(""); setId(value); }
  return <div className="min-w-0 space-y-6">
    <header><h1 className="text-3xl font-bold">Dataset Explorer</h1><p>Sources, licences, periods, splits and permitted samples. Datasets from different places remain separate.</p></header>
    {listError && <ErrorState message={listError} />}
    {!datasets && !listError && <LoadingState message="Loading dataset manifests…" />}
    {datasets?.length === 0 && <EmptyState title="No dataset manifests" description="No valid manifests were found. No example datasets are substituted." />}
    {!!datasets?.length && <label className="grid min-w-0 gap-1">Dataset
      <select className="w-full min-w-0 max-w-full rounded border p-2" value={id} onChange={(e) => select(e.target.value)}>
        {datasets.map((data, i) => <option key={i} value={data.dataset_id}>{data.dataset_id} · {data.label} · {data.geography}</option>)}
      </select>
    </label>}
    {error && <ErrorState message={error} />}
    {id && !manifest && !error && <LoadingState message="Loading selected manifest…" />}
    {manifest && <Manifest manifest={manifest} sample={sample} sampleError={sampleError} samplePending={samplePending} />}
  </div>;
}
