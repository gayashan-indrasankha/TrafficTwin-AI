"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { TimeSeriesChart } from "@/components/charts/shared-charts";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { StationStrip } from "@/components/map/station-strip";
import { PageHeader } from "@/components/shell/page-header";
import { Button } from "@/components/ui/button";
import { Stat } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { getObservationOptions, getObservations, type ObservationSource } from "@/lib/api/client";
import type { Observation } from "@/lib/contracts/Observation";
import { GpsPage } from "@/components/gps/gps-page";

export function GpsSensorsPage() {
  const [view, setView] = useState<"gps" | "sensors">("gps");
  const views = <Segmented name="Recorded observation views" value={view} onChange={setView} options={[{ id: "gps", text: "Porto GPS" }, { id: "sensors", text: "SR-87 Sensors" }]} />;
  return view === "gps" ? <GpsPage views={views} /> : <SensorsPage views={views} />;
}

const displayUnit = (unit: string) => unit === "vehicles/interval" ? "vehicles per 5 min" : unit;
const stamp = (ms: number) => new Date(ms).toISOString().replace(".000Z", "Z");

export function SensorsPage({ views }: { views?: ReactNode }) {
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

  const values = rows.flatMap((row) => (row.value === null ? [] : [row.value]));
  const number = (value: number) => value.toLocaleString("en-US", { maximumFractionDigits: 1 });
  const unit = source?.metric === "flow" ? "veh / 5 min" : source?.unit;
  return <div className="space-y-5">
    <PageHeader title="SR-87 Sensors" place="bay-area" actions={views}>
      Recorded five-minute readings from eleven stations on the northbound freeway. All times are UTC.
    </PageHeader>
    {error && <ErrorState message={error} />}
    {!catalogue && !error && <LoadingState message="Loading sensor options…" />}
    {catalogue && source && <form onSubmit={load} className="panel">
      <div className="px-5 pt-5"><StationStrip stations={catalogue.stations} selected={station} onSelect={(id) => { reset(); setStation(id); }} /></div>
      <div className="grid items-end gap-5 p-5 sm:grid-cols-2 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_minmax(0,1.3fr)_minmax(0,1fr)_auto]">
      <label className="block text-sm font-semibold">Dataset
        <select className="control mt-1.5 font-normal" value={source.metric} onChange={(event) => {
          const next = catalogue.sources.find((item) => item.metric === event.target.value);
          if (!next) return;
          reset(); setSource(next); setStart(next.start_utc.slice(0, 16));
        }}>
          {catalogue.sources.map((item) => <option key={item.metric} value={item.metric}>{item.source_id === "largest" ? "LargeST flow, 2019" : "PEMS-BAY speed, 2017"}</option>)}
        </select>
      </label>
      <label className="block text-sm font-semibold">Sensor
        <select className="control mt-1.5 font-normal" value={station} onChange={(event) => { reset(); setStation(event.target.value); }}>
          {catalogue.stations.map((id) => <option key={id}>{id}</option>)}
        </select>
      </label>
      <label className="block text-sm font-semibold">Start (UTC)
        <input className="control mt-1.5 font-normal tabular-nums" type="datetime-local" required step={300} min={source.start_utc.slice(0, 16)}
          max={stamp(Date.parse(source.end_utc) - hours * 3600_000).slice(0, 16)}
          value={start} onChange={(event) => { reset(); setStart(event.target.value); }} />
      </label>
      <label className="block text-sm font-semibold">Window
        <select className="control mt-1.5 font-normal" value={hours} onChange={(event) => { reset(); setHours(Number(event.target.value)); }}>
          <option value={1}>1 hour</option><option value={6}>6 hours</option><option value={24}>24 hours</option>
        </select>
      </label>
      <Button type="submit" disabled={pending}>Load observations</Button>
      </div>
    </form>}
    {pending && <LoadingState message="Loading recorded observations…" />}
    {source && rows.length > 0 && <section className="space-y-5" aria-label="Sensor observations">
      <div className="panel p-5"><p className="mb-3 flex items-center gap-2 text-sm font-bold">This window<DataLabelBadge label="observed" /></p>
      <dl className="grid grid-cols-2 gap-5 lg:grid-cols-5">
        <Stat name="Lowest" value={values.length ? number(Math.min(...values)) : "–"} unit={unit} />
        <Stat name="Mean" value={values.length ? number(values.reduce((sum, value) => sum + value, 0) / values.length) : "–"} unit={unit} />
        <Stat name="Highest" value={values.length ? number(Math.max(...values)) : "–"} unit={unit} />
        <Stat name="Missing readings" value={`${rows.length - values.length} of ${rows.length}`} />
        <Stat name="Marked as suspect" value={rows.filter((row) => row.quality_flag === "suspect").length} />
      </dl></div>
      <TimeSeriesChart history={rows} title={`Sensor ${station}, ${source.metric} (UTC)`} unit={displayUnit(source.unit)} label="observed" />
      <div className="panel">
        <div className="panel-head"><h2 className="text-base font-bold">All readings</h2><DataLabelBadge label="observed" /><span className="ml-auto text-sm text-muted">{source.dataset_version}, {displayUnit(source.unit)}</span></div>
        <div className="max-h-96 overflow-auto" tabIndex={0} role="group" aria-label="Table of readings">
          <table className="data-table">
            <caption className="sr-only">Recorded sensor readings and quality flags</caption>
            <thead className="sticky top-0 bg-surface"><tr><th scope="col">Time (UTC)</th><th scope="col" className="num">Reading</th><th scope="col">Quality flag</th></tr></thead>
            <tbody>{rows.map((row) => <tr key={row.timestamp_utc}>
              <td>{row.timestamp_utc.slice(0, 16).replace("T", " ")}</td><td className="num font-bold">{row.value === null ? "Missing" : row.value.toLocaleString("en-US", { maximumFractionDigits: 2 })}</td>
              <td><span className={row.quality_flag === "suspect" ? "font-bold text-closed-ink" : "text-muted"}>{row.quality_flag}</span></td>
            </tr>)}</tbody>
          </table>
        </div>
      </div>
    </section>}
    {catalogue && <ul className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-muted" aria-label="Sensor data sources and licences">
      <li><a className="link font-medium" href="https://www.kaggle.com/datasets/liuxu77/largest">LargeST 2019 flow</a>
        {", "}<a className="link font-medium" href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a></li>
      <li><a className="link font-medium" href="https://zenodo.org/records/5146275">PEMS-BAY 2017 speed</a>
        {", "}<a className="link font-medium" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></li>
    </ul>}
  </div>;
}
