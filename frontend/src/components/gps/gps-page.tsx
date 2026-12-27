"use client";

import { useState } from "react";
import { GpsMap } from "./gps-map";
import { getGpsAggregates, predictTravelTime } from "@/lib/api/client";
import type { GpsAggregate } from "@/lib/contracts/GpsAggregate";
import type { TravelTimePrediction } from "@/lib/contracts/TravelTimePrediction";

export function GpsPage() {
  const [hour, setHour] = useState("2013-07-01T13:00:00Z");
  const [rows, setRows] = useState<GpsAggregate[]>([]);
  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [departure, setDeparture] = useState("2013-08-24T13:00:00Z");
  const [result, setResult] = useState<TravelTimePrediction | null>(null);
  const [error, setError] = useState("");
  async function load() {
    try { setError(""); setRows(await getGpsAggregates(hour)); }
    catch (issue) { setError(issue instanceof Error ? issue.message : "Could not load Porto aggregates"); }
  }
  async function predict() {
    try { setError(""); setResult(await predictTravelTime({ origin_cell: origin, destination_cell: destination, departure_utc: departure })); }
    catch (issue) { setResult(null); setError(issue instanceof Error ? issue.message : "Could not predict travel time"); }
  }
  return <div className="space-y-6">
    <h1 className="text-3xl font-bold">Porto GPS</h1>
    <p>Recorded taxi speeds by origin cell and UTC hour. Only aggregate speeds are shown.</p>
    <div className="flex gap-3"><label>Recorded hour UTC <input className="border p-2" value={hour} onChange={(e) => setHour(e.target.value)} /></label><button className="border p-2" onClick={load}>Load speeds</button></div>
    <GpsMap rows={rows} />
    <p>Observed: {rows.length} cells. Colour shows mean speed in km/h. Sparse cells are omitted.</p>
    <h2 className="text-xl font-semibold">Travel time estimate</h2>
    <p>Enter a supported Porto origin and destination cell. The destination must be known before departure.</p>
    <div className="flex flex-wrap gap-3">
      <label>Origin cell <input className="border p-2" list="porto-cells" value={origin} onChange={(e) => setOrigin(e.target.value)} /></label>
      <label>Destination cell <input className="border p-2" list="porto-cells" value={destination} onChange={(e) => setDestination(e.target.value)} /></label>
      <datalist id="porto-cells">{rows.map((row) => <option key={row.cell_id} value={row.cell_id} />)}</datalist>
      <label>Departure UTC <input className="border p-2" value={departure} onChange={(e) => setDeparture(e.target.value)} /></label>
      <button className="border p-2" onClick={predict}>Estimate</button>
    </div>
    {error && <p role="alert">{error}</p>}
    {result && <p>ML estimate: {result.travel_time_s.toFixed(0)} seconds. Model {result.model_version}.</p>}
  </div>;
}
