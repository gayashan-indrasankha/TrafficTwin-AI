"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { TimeSeriesChart } from "@/components/charts/shared-charts";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { Button } from "@/components/ui/button";
import { getObservationOptions, getObservations, type ObservationSource } from "@/lib/api/client";
import type { Observation } from "@/lib/contracts/Observation";
import { GpsPage } from "@/components/gps/gps-page";

export function GpsSensorsPage() {
  const [view, setView] = useState<"gps" | "sensors">("gps");
  return <>
    <nav className="mb-5 flex gap-2" aria-label="Recorded observation views">
      <Button variant={view === "gps" ? "default" : "outline"} aria-pressed={view === "gps"} onClick={() => setView("gps")}>Porto GPS</Button>
      <Button variant={view === "sensors" ? "default" : "outline"} aria-pressed={view === "sensors"} onClick={() => setView("sensors")}>SR-87 Sensors</Button>
    </nav>
    {view === "gps" ? <GpsPage /> : <SensorsPage />}
  </>;
}

const displayUnit = (unit: string) => unit === "vehicles/interval" ? "vehicles per 5 min" : unit;
const stamp = (ms: number) => new Date(ms).toISOString().replace(".000Z", "Z");

export function SensorsPage() {
  const [catalogue, setCatalogue] = useState<Awaited<ReturnType<typeof getObservationOptions>>>();
  const [source, setSource] = useState<ObservationSource>();
  const [station, setStation] = useState("");
  const [start, setStart] = useState("");
  const [hours, setHours] = useState(1);
  const [rows, setRows] = useState<Observation[]>([]);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const active = useRef<AbortController | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getObservationOptions(controller.signal).then((value) => {
      if (controller.signal.aborted) return;
      setCatalogue(value);
      setSource(value.sources[0]);
      setStart(value.sources[0].start_utc.slice(0, 16));
      setStation(value.stations[0]);
    }).catch((cause: unknown) => {
      if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Sensor options unavailable.");
    });
    return () => { controller.abort(); active.current?.abort(); };
  }, []);

  function reset() {
    active.current?.abort();
    setRows([]);
    setError("");
    setPending(false);
  }

  async function load(event: FormEvent) {
    event.preventDefault();
    if (!catalogue || !source) return;
    reset();
    const from = Date.parse(start + "Z");
    const to = from + hours * 3600_000;
    if (!Number.isFinite(from) || from % 300_000 || from < Date.parse(source.start_utc) || to > Date.parse(source.end_utc)) {
      setError("Choose a five-minute UTC start and a window inside the recorded period.");
      return;
    }
    const controller = new AbortController();
    active.current = controller;
    setPending(true);
    try {
      const values = await getObservations({
        workspace: catalogue.workspace, metric: source.metric, location_id: station, start_utc: stamp(from), end_utc: stamp(to),
      }, controller.signal);
      if (!controller.signal.aborted) setRows(values);
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Sensor data unavailable.");
    } finally {
      if (!controller.signal.aborted) setPending(false);
    }
  }

  return <div className="space-y-5">
    <header>
      <h1 className="text-3xl font-bold">SR-87 Sensors</h1>
      <p className="mt-2 text-slate-600">Recorded five-minute observations for the northbound Bay Area corridor. All times are UTC.</p>
    </header>
    {error && <ErrorState message={error} />}
    {!catalogue && !error && <LoadingState message="Loading sensor options…" />}
    {catalogue && <ul className="space-y-1 text-sm text-slate-600" aria-label="Sensor data sources and licences">
      <li><a className="font-medium underline" href="https://www.kaggle.com/datasets/liuxu77/largest">LargeST 2019 flow</a>
        {" · "}<a className="underline" href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a></li>
      <li><a className="font-medium underline" href="https://zenodo.org/records/5146275">PEMS-BAY 2017 speed</a>
        {" · "}<a className="underline" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></li>
    </ul>}
    {catalogue && source && <form onSubmit={load} className="flex flex-wrap items-end gap-4 rounded-xl border bg-white p-4">
      <label className="grid gap-1 text-sm">Dataset
        <select className="rounded border p-2" value={source.metric} onChange={(event) => {
          const next = catalogue.sources.find((item) => item.metric === event.target.value);
          if (!next) return;
          reset(); setSource(next); setStart(next.start_utc.slice(0, 16));
        }}>
          {catalogue.sources.map((item) => <option key={item.metric} value={item.metric}>{item.source_id === "largest" ? "LargeST flow · 2019" : "PEMS-BAY speed · 2017"}</option>)}
        </select>
      </label>
      <label className="grid gap-1 text-sm">Sensor
        <select className="rounded border p-2" value={station} onChange={(event) => { reset(); setStation(event.target.value); }}>
          {catalogue.stations.map((id) => <option key={id}>{id}</option>)}
        </select>
      </label>
      <label className="grid gap-1 text-sm">Start (UTC)
        <input className="rounded border p-2" type="datetime-local" required step={300} min={source.start_utc.slice(0, 16)}
          max={stamp(Date.parse(source.end_utc) - hours * 3600_000).slice(0, 16)}
          value={start} onChange={(event) => { reset(); setStart(event.target.value); }} />
      </label>
      <label className="grid gap-1 text-sm">Window
        <select className="rounded border p-2" value={hours} onChange={(event) => { reset(); setHours(Number(event.target.value)); }}>
          <option value={1}>1 hour</option><option value={6}>6 hours</option><option value={24}>24 hours</option>
        </select>
      </label>
      <Button type="submit" disabled={pending}>Load observations</Button>
    </form>}
    {pending && <LoadingState message="Loading recorded observations…" />}
    {source && rows.length > 0 && <section className="space-y-4" aria-label="Sensor observations">
      <TimeSeriesChart history={rows} title={`Sensor ${station} · ${source.metric} (UTC)`} unit={displayUnit(source.unit)} label="observed" />
      <p className="flex flex-wrap items-center gap-2 text-sm"><DataLabelBadge label="observed" /> {source.dataset_version} · {displayUnit(source.unit)}</p>
      <div className="max-h-96 overflow-auto rounded-xl border bg-white">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">Recorded sensor readings and quality flags</caption>
          <thead className="sticky top-0 bg-slate-100">
            <tr><th className="p-3" scope="col">Time (UTC)</th><th scope="col">Reading</th><th scope="col">Quality flag</th></tr>
          </thead>
          <tbody>{rows.map((row) => <tr className="border-t" key={row.timestamp_utc}>
            <td className="p-3">{row.timestamp_utc}</td><td>{row.value === null ? "Missing" : row.value.toLocaleString("en-US", { maximumFractionDigits: 2 })}</td>
            <td><span className={row.quality_flag === "suspect" ? "font-semibold text-amber-800" : "text-slate-700"}>{row.quality_flag}</span></td>
          </tr>)}</tbody>
        </table>
      </div>
    </section>}
  </div>;
}
