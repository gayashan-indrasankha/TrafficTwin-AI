"use client";

import { useRef, useState } from "react";
import { GpsMap } from "./gps-map";
import { getGpsAggregates, predictTravelTime } from "@/lib/api/client";
import type { GpsAggregate } from "@/lib/contracts/GpsAggregate";
import type { TravelTimePrediction } from "@/lib/contracts/TravelTimePrediction";
import { DataLabelBadge } from "@/components/status/data-label-badge";

export function GpsPage() {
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
  async function load() {
    setError(""); setRows([]); setLoaded(false);
    try { setRows(await getGpsAggregates(hour)); setLoaded(true); }
    catch (issue) { setError(issue instanceof Error ? issue.message : "Could not load Porto aggregates"); }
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
  return <div className="space-y-6">
    <h1 className="text-3xl font-bold">Porto GPS</h1>
    <p><DataLabelBadge label="observed" /> Recorded taxi speeds by origin cell and UTC hour. Source: UCI Porto taxi data, CC BY 4.0, July–August 2013. Only aggregate speeds are shown.</p>
    <div className="flex gap-3"><label>Recorded hour UTC <input className="border p-2" value={hour} onChange={(e) => setHour(e.target.value)} /></label><button className="border p-2" onClick={load}>Load speeds</button></div>
    <GpsMap rows={rows} />
    {loaded && rows.length > 0 && <p>Observed: {rows.length} cells. Speed colours: red 0 km/h, amber 30 km/h, green 60 km/h or more. Sparse cells are omitted.</p>}
    {loaded && rows.length === 0 && <p>No data for this hour.</p>}
    <h2 className="text-xl font-semibold">Travel time estimate</h2>
    <p>Enter a supported Porto origin and destination cell. The destination must be known before departure.</p>
    <div className="flex flex-wrap gap-3">
      <label>Origin cell <input className="border p-2" list="porto-cells" value={origin} onChange={(e) => { setOrigin(e.target.value); clearEstimate(); }} /></label>
      <label>Destination cell <input className="border p-2" list="porto-cells" value={destination} onChange={(e) => { setDestination(e.target.value); clearEstimate(); }} /></label>
      <datalist id="porto-cells">{rows.map((row) => <option key={row.cell_id} value={row.cell_id} />)}</datalist>
      <label>Departure UTC <input className="border p-2" value={departure} onChange={(e) => { setDeparture(e.target.value); clearEstimate(); }} /></label>
      <button className="border p-2" onClick={predict}>Estimate</button>
    </div>
    {error && <p role="alert">{error}</p>}
    {result && <p><DataLabelBadge label="ml_estimate" /> Travel time: {result.travel_time_s.toFixed(0)} seconds. Model {result.model_version}.</p>}
  </div>;
}
