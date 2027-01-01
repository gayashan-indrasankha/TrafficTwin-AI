"use client";

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { GpsMap } from "./gps-map";
import { getGpsAggregates, predictTravelTime } from "@/lib/api/client";
import type { GpsAggregate } from "@/lib/contracts/GpsAggregate";
import type { TravelTimePrediction } from "@/lib/contracts/TravelTimePrediction";
import { PageHeader } from "@/components/shell/page-header";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState } from "@/components/status/feedback";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { speedColor, speedStops } from "./cells";

const asUtc = (local: string) => (local ? `${local.slice(0, 16)}:00Z` : "");
const asLocal = (utc: string) => utc.slice(0, 16);

export function GpsPage({ views }: { views?: ReactNode }) {
  const [hour, setHour] = useState("2013-07-01T13:00:00Z");
  const [rows, setRows] = useState<GpsAggregate[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [departure, setDeparture] = useState("2013-08-24T13:00:00Z");
  const [result, setResult] = useState<TravelTimePrediction | null>(null);
  const [error, setError] = useState("");
  const estimateRequest = useRef(0);
  function clearEstimate() { estimateRequest.current += 1; setResult(null); }
  const loadRequest = useRef(0);
  const load = useCallback(async (at: string) => {
    const request = ++loadRequest.current;
    setError(""); setRows([]); setLoaded(false);
    try {
      const answer = await getGpsAggregates(at);
      if (request === loadRequest.current) { setRows(answer); setLoaded(true); }
    } catch (issue) {
      if (request === loadRequest.current) setError(issue instanceof Error ? issue.message : "Could not load Porto aggregates");
    }
  }, []);
  // The first hour is loaded once, so the map is not empty when the page opens.
  useEffect(() => {
    const first = setTimeout(() => void load("2013-07-01T13:00:00Z"), 0);
    return () => clearTimeout(first);
  }, [load]);
  function pick(cell: string) {
    clearEstimate();
    if (!origin || destination) { setOrigin(cell); setDestination(""); } else setDestination(cell);
  }
  async function predict() {
    const request = ++estimateRequest.current;
    setError(""); setResult(null);
    try {
      const answer = await predictTravelTime({ origin_cell: origin, destination_cell: destination, departure_utc: departure });
      if (request === estimateRequest.current) setResult(answer);
    } catch (issue) {
      if (request === estimateRequest.current) setError(issue instanceof Error ? issue.message : "Could not predict travel time");
    }
  }
  const ranked = [...rows].sort((a, b) => a.mean_speed_kmh - b.mean_speed_kmh);
  const gradient = `linear-gradient(90deg, ${speedStops.map(([, color]) => color).join(", ")})`;
  return <div className="space-y-5">
    <PageHeader title="Porto GPS" place="porto" actions={views}>
      Recorded taxi speeds by start area and hour, and an estimate of the time for one trip.
    </PageHeader>
    {error && <ErrorState message={error} />}
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_21rem]">
      <section aria-label="Taxi speed map" className="panel flex flex-col overflow-hidden">
        <form className="panel-head" onSubmit={(event) => { event.preventDefault(); void load(hour); }}>
          <h2 className="text-base font-bold">Taxi speeds</h2><DataLabelBadge label="observed" />
          <label className="ml-auto flex items-center gap-2 text-sm max-sm:w-full max-sm:flex-wrap font-semibold"><span className="whitespace-nowrap">Recorded hour (UTC)</span>
            <input type="datetime-local" step={3600} min="2013-07-01T00:00" max="2013-08-31T23:00" className="control !h-9 sm:!w-60 font-normal tabular-nums" value={asLocal(hour)} onChange={(e) => setHour(asUtc(e.target.value))} /></label>
          <Button type="submit" variant="outline" className="!h-9">Load speeds</Button>
        </form>
        <div className="flex-1"><GpsMap rows={rows} origin={origin} destination={destination} onPick={pick} /></div>
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-line px-5 py-3 text-sm">
          <span aria-hidden="true" className="flex items-center gap-2 tabular-nums"><span>0</span><span className="h-2.5 w-40 rounded-[2px]" style={{ background: gradient }} /><span>60+ km/h</span></span>
          {loaded && rows.length > 0 && <p className="text-muted">Observed: {rows.length} cells. Speed colours: red 0 km/h, amber 30 km/h, green 60 km/h or more. Sparse cells are omitted.</p>}
          {loaded && rows.length === 0 && <p className="font-semibold">No data for this hour.</p>}
        </div>
      </section>
      <div className="flex flex-col gap-5">
        <Panel title="Travel time estimate" label={<DataLabelBadge label="ml_estimate" />}>
          <form className="space-y-4" onSubmit={(event) => { event.preventDefault(); void predict(); }}>
            <p className="text-sm text-muted">Click a start square and then an end square on the map, or type the cell names. The model needs the destination before the trip starts.</p>
            <label className="block text-sm font-semibold">Origin cell<input className="control mt-1.5 font-normal tabular-nums" list="porto-cells" value={origin} onChange={(e) => { setOrigin(e.target.value); clearEstimate(); }} /></label>
            <label className="block text-sm font-semibold">Destination cell<input className="control mt-1.5 font-normal tabular-nums" list="porto-cells" value={destination} onChange={(e) => { setDestination(e.target.value); clearEstimate(); }} /></label>
            <datalist id="porto-cells">{rows.map((row) => <option key={row.cell_id} value={row.cell_id} />)}</datalist>
            <label className="block text-sm font-semibold">Departure (UTC)<input type="datetime-local" className="control mt-1.5 font-normal tabular-nums" value={asLocal(departure)} onChange={(e) => { setDeparture(asUtc(e.target.value)); clearEstimate(); }} /></label>
            <Button type="submit" className="w-full">Estimate</Button>
          </form>
          <div aria-live="polite">{result && <div className="mt-5 border-t border-line pt-4">
            <p className="text-[2rem] font-extrabold leading-tight tabular-nums">{Math.floor(result.travel_time_s / 60)}<span className="mx-1 text-base font-bold text-muted">min</span>{String(Math.round(result.travel_time_s % 60)).padStart(2, "0")}<span className="ml-1 text-base font-bold text-muted">s</span></p>
            <p className="text-sm text-muted">Travel time: {result.travel_time_s.toFixed(0)} seconds. Model {result.model_version}.</p>
          </div>}</div>
        </Panel>
        {ranked.length > 0 && <section aria-label="Slowest and fastest areas" className="panel p-5 text-sm">
          <h2 className="text-base font-bold">All areas in this hour</h2>
          <ul className="mt-2 max-h-52 space-y-0.5 overflow-y-auto pr-2 tabular-nums">
            {ranked.map((row) => <li key={row.cell_id} className="flex items-center gap-2"><span aria-hidden="true" className="size-3 shrink-0 rounded-[2px]" style={{ background: speedColor(row.mean_speed_kmh) }} />
              <span className="text-muted">{row.cell_id}</span><span className="ml-auto font-bold">{row.mean_speed_kmh?.toFixed(1)}</span><span className="w-14 text-right text-muted">{row.count} trips</span></li>)}
          </ul>
        </section>}
      </div>
    </div>
    <p className="text-sm text-muted">Source: UCI Porto taxi data, CC BY 4.0, July–August 2013. Only aggregate speeds are shown. <a className="link font-medium" href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a></p>
  </div>;
}
