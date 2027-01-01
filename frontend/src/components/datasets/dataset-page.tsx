"use client";

import { useEffect, useState } from "react";
import { PageHeader } from "@/components/shell/page-header";
import { PlaceSign } from "@/components/shell/place-sign";
import { DataLabelBadge, labelColor } from "@/components/status/data-label-badge";
import { EmptyState, ErrorState, LoadingState } from "@/components/status/feedback";
import { getDataset, getDatasets, getDatasetSample } from "@/lib/api/client";
import type { DatasetManifest } from "@/lib/contracts/DatasetManifest";
import { places, type PlaceId } from "@/lib/places";
import { cn } from "@/lib/utils";
import { fixturePreview, recordedCounts, webSource } from "./dataset-data";
import { Periods, placeOf } from "./periods";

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
  const place = placeOf(manifest);
  return <section aria-label="Dataset manifest" className="panel">
    <div className="flex flex-wrap items-start justify-between gap-4 p-5">
      <div className="min-w-0"><h2 className="text-xl font-bold [overflow-wrap:anywhere]">{manifest.dataset_id}</h2>
        <p className="mt-1.5 text-sm text-muted"><DataLabelBadge label={manifest.label} /> Recorded metadata for this dataset only. This is not a live feed.</p></div>
      {place ? <PlaceSign place={place} /> : null}
    </div>
    <dl className="grid border-t border-line text-sm md:grid-cols-2">{fields.map(([key, value]) => <div key={key} className={cn("min-w-0 border-b border-line px-5 py-2.5", key === "Checksum" && "md:col-span-2")}><dt className="text-muted">{key}</dt><dd className="font-semibold [overflow-wrap:anywhere]">{value}</dd></div>)}
      <div className="min-w-0 border-b border-line px-5 py-2.5 md:col-span-2"><dt className="text-muted">Source</dt><dd className="[overflow-wrap:anywhere]">{webSource(manifest.source_url) ?
        <a className="link" href={manifest.source_url}>{manifest.source_url}</a> : manifest.source_url}</dd></div>
    </dl>
    <div className="space-y-7 py-6">
      <div>
        <h3 className="px-5 font-bold">Splits and recorded counts</h3>
        <p className="mt-1 max-w-4xl px-5 text-sm text-muted">Counts below are explicitly recorded in the manifest, not calculated from date ranges. Different split schemes stay separate. Missing counts are unavailable, never zero.</p>
        <div className="mt-2 overflow-x-auto"><table className="data-table"><caption className="sr-only">Dataset split metadata</caption>
          <thead><tr><th scope="col">Split or note</th><th scope="col">Recorded description / boundaries</th><th scope="col">Recorded count</th></tr></thead>
          <tbody>{Object.entries(manifest.splits).map(([key, description]) => <tr key={key}><th scope="row">{key}</th><td className="min-w-48 break-words">{description}</td><td className="whitespace-nowrap">{recordedCounts(description)}</td></tr>)}</tbody>
        </table></div>
      </div>
      <div>
        <h3 className="px-5 font-bold">Sample rows</h3>
        <div className="mt-1 px-5">{sampleError && <ErrorState message={sampleError} />}
        {samplePending ? <LoadingState message="Checking permitted sample…" /> : preview ?
          <p className="max-w-4xl text-sm text-muted"><DataLabelBadge label="synthetic" /> First five source-format fixture rows from data/fixtures/pems_bay_corridor_synthetic.csv. Speeds are mph; timestamps are Pacific local time. This is an invented test fixture, not a sample of observed PEMS-BAY. Source zeros and invalid values are retained for testing; blanks are Missing. No imputation or cleaning is performed here.</p>
          : !sampleError && <p className="text-sm text-muted">No permitted sample available. Raw datasets and GPS trajectories are never exposed by this page.</p>}</div>
        {!samplePending && preview ? <div className="mt-2 overflow-x-auto"><table className="data-table"><caption className="sr-only">Synthetic fixture sample rows</caption>
          <thead><tr>{preview.columns.map((name) => <th scope="col" key={name}>{name}</th>)}</tr></thead>
          <tbody>{preview.rows.map((row, i) => <tr key={i}>{row.map((value, j) => <td className="whitespace-nowrap" key={j}>{value ?? "Missing"}</td>)}</tr>)}</tbody>
        </table></div> : null}
      </div>
      <div className="px-5">
        <h3 className="font-bold">Limitations</h3>
        {manifest.limitations.length ? <ul className="mt-2 max-w-4xl list-disc space-y-1.5 pl-5 text-sm marker:text-line-strong">{manifest.limitations.map((limit, i) => <li className="break-words" key={i}>{limit}</li>)}</ul> : <p className="text-sm">No limitations recorded; this does not establish unrestricted use.</p>}
      </div>
    </div>
  </section>;
}

/** All datasets by place. On small screens a select box takes its job. */
function DatasetList({ datasets, selected, onSelect }: { datasets: DatasetManifest[]; selected: string; onSelect: (id: string) => void }) {
  const order: (PlaceId | null)[] = ["bay-area", "porto", "team-cctv", "six-node", null];
  return <nav aria-label="Datasets by place" className="sticky top-20 hidden max-h-[calc(100vh-6.5rem)] space-y-5 overflow-y-auto pr-1 lg:block">
    {order.map((place) => {
      const items = datasets.filter((item) => placeOf(item) === place);
      if (!items.length) return null;
      return <div key={place ?? "other"}>
        <p className="mb-1.5 flex items-center gap-2 text-sm font-bold"><span aria-hidden="true" className="h-4 w-1.5 rounded-[1px]" style={{ background: place ? places[place].color : "var(--line-strong)" }} />{place ? places[place].name : "Other"}</p>
        <ul>{items.map((item, i) => <li key={i}><button type="button" aria-current={item.dataset_id === selected || undefined} onClick={() => onSelect(item.dataset_id)}
          className={cn("flex w-full items-baseline gap-2 rounded-control px-3 py-1.5 text-left text-sm", item.dataset_id === selected ? "bg-surface font-bold shadow-[inset_3px_0_0_var(--brand)]" : "text-muted hover:bg-surface hover:text-ink")}>
          <span className="min-w-0 [overflow-wrap:anywhere]">{item.dataset_id}</span><span aria-hidden="true" title={item.label} className="ml-auto size-2 shrink-0 rounded-[1px]" style={{ background: labelColor(item.label) }} /></button></li>)}</ul>
      </div>;
    })}
  </nav>;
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
  return <div className="min-w-0 space-y-5">
    <PageHeader title="Dataset Explorer">Sources, licences, periods, splits and permitted samples. Datasets from different places remain separate.</PageHeader>
    {listError && <ErrorState message={listError} />}
    {!datasets && !listError && <LoadingState message="Loading dataset manifests…" />}
    {datasets?.length === 0 && <EmptyState title="No dataset manifests" description="No valid manifests were found. No example datasets are substituted." />}
    {!!datasets?.length && <>
      <Periods datasets={datasets} />
      <div className="grid gap-5 lg:grid-cols-[18rem_minmax(0,1fr)]">
        <div>
          <label className="block text-sm font-semibold lg:hidden">Dataset
            <select className="control mt-1.5 font-normal" value={id} onChange={(e) => select(e.target.value)}>
              {datasets.map((data, i) => <option key={i} value={data.dataset_id}>{data.dataset_id} · {data.label} · {data.geography}</option>)}
            </select>
          </label>
          <DatasetList datasets={datasets} selected={id} onSelect={select} />
        </div>
        <div className="min-w-0">
          {error && <ErrorState message={error} />}
          {id && !manifest && !error && <LoadingState message="Loading selected manifest…" />}
          {manifest && <Manifest manifest={manifest} sample={sample} sampleError={sampleError} samplePending={samplePending} />}
        </div>
      </div>
    </>}
  </div>;
}
