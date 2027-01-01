"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { TimeSeriesChart } from "@/components/charts/shared-charts";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { Button } from "@/components/ui/button";
import {
  createFlowForecast, createSpeedForecast, getFlowForecastOptions, getSpeedForecastOptions,
  type FlowForecastOptions, type SpeedForecastOptions,
} from "@/lib/api/client";
import type { ForecastResult } from "@/lib/contracts/ForecastResult";
import { SensorMap } from "./sensor-map";

export function ForecastingPage() {
  const [metric, setMetric] = useState<"speed" | "flow">("speed");
  return <>
    <nav className="mb-5 flex gap-2" aria-label="Forecast metrics">
      <Button variant={metric === "speed" ? "default" : "outline"} aria-pressed={metric === "speed"} onClick={() => setMetric("speed")}>Speed</Button>
      <Button variant={metric === "flow" ? "default" : "outline"} aria-pressed={metric === "flow"} onClick={() => setMetric("flow")}>Flow</Button>
    </nav>
    <ForecastReplay key={metric} metric={metric} />
  </>;
}

function ForecastReplay({ metric }: { metric: "speed" | "flow" }) {
  const flow = metric === "flow";
  const title = flow ? "Flow" : "Speed";
  const unit = flow ? "vehicles per 5 min" : "km/h";
  const [options, setOptions] = useState<SpeedForecastOptions | FlowForecastOptions | null>(null);
  const [sensor, setSensor] = useState("");
  const [origin, setOrigin] = useState("");
  const [result, setResult] = useState<ForecastResult | null>(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const generation = useRef(0);
  useEffect(() => {
    const controller = new AbortController();
    const getOptions = metric === "flow" ? getFlowForecastOptions : getSpeedForecastOptions;
    getOptions(controller.signal).then((value) => {
      if (controller.signal.aborted) return;
      setOptions(value); setSensor(value.sensors[0]?.location_id ?? "");
      setOrigin(value.test_start_utc.slice(0, 16));
    }).catch((issue) => { if (!controller.signal.aborted) setError(issue instanceof Error ? issue.message : "Replay options unavailable"); });
    return () => { controller.abort(); generation.current += 1; };
  }, [metric]);

  function clearResult() { generation.current += 1; setResult(null); setError(""); setPending(false); }
  function selectSensor(id: string) { clearResult(); setSensor(id); }
  async function forecast(event: FormEvent) {
    event.preventDefault();
    if (!options) return;
    const stamp = Date.parse(`${origin}Z`);
    if (!Number.isFinite(stamp) || stamp % 300_000 || stamp < Date.parse(options.test_start_utc) || stamp >= Date.parse(options.test_end_utc_exclusive)) {
      setError("Choose a five-minute UTC origin inside the test period."); return;
    }
    const token = ++generation.current;
    setPending(true); setError(""); setResult(null);
    try {
      const create = flow ? createFlowForecast : createSpeedForecast;
      const answer = await create({ schema_version: "1.0", label: "forecast_replay", source_id: options.source_id,
        location_id: sensor, metric, origin_utc: new Date(stamp).toISOString().replace(".000Z", "Z"), horizons_min: [15, 30, 60] });
      if (token === generation.current) setResult(answer);
    } catch (issue) {
      if (token === generation.current) setError(issue instanceof Error ? issue.message : "Could not load forecast");
    } finally { if (token === generation.current) setPending(false); }
  }

  return <div className="space-y-6">
    <header className="space-y-2"><h1 className="text-3xl font-bold">{title} forecasting</h1>
      <p><DataLabelBadge label="forecast_replay" /> Replayed {metric} forecasts for SR-87 northbound in the bay-area workspace, based on recorded traffic.</p>
    </header>
    {error && <ErrorState message={error} />}
    {!options && !error && <LoadingState message={`Loading ${metric} replay options…`} />}
    {options && <>
      <p className="text-sm text-slate-600">Source: <a className="underline" href={options.source_url}>{flow ? "LargeST" : "PEMS-BAY"}</a> ({options.licence}). Dataset: {options.dataset_id}. {"scheme" in options && <>Split: {options.scheme}. </>}All times are UTC.</p>
      {"scheme" in options && <SensorMap sensors={options.sensors} selected={sensor} onSelect={selectSensor} />}
      <form onSubmit={forecast} className="flex flex-wrap items-end gap-4 rounded-xl border bg-white p-4">
        <label className="grid gap-1 text-sm font-medium">{title} sensor
          <select className="rounded border p-2" value={sensor} onChange={(e) => selectSensor(e.target.value)}>
            {options.sensors.map((s) => <option key={s.location_id} value={s.location_id}>Sensor {s.location_id}</option>)}
          </select>
        </label>
        <label className="grid gap-1 text-sm font-medium">Forecast origin (UTC)
          <input className="rounded border p-2" type="datetime-local" required step={300}
            min={options.test_start_utc.slice(0, 16)} max={new Date(Date.parse(options.test_end_utc_exclusive) - 300_000).toISOString().slice(0, 16)}
            value={origin} onChange={(e) => { clearResult(); setOrigin(e.target.value); }} />
        </label>
        <Button type="submit" disabled={pending || !sensor}>{pending ? "Loading forecast…" : `Show ${metric} forecast`}</Button>
      </form>
      <p className="text-sm text-slate-600">Test origins: {options.test_start_utc} inclusive to {options.test_end_utc_exclusive} exclusive, at five-minute intervals.</p>
      {pending && <LoadingState message={`Loading frozen ${metric} models…`} />}
      {!result && !pending && <p>Select a sensor and origin, then request a forecast. Missing required history is reported without filling gaps.</p>}
    </>}
    {result && <section aria-label={`${title} forecast result`} className="space-y-4">
      <h2 className="text-xl font-semibold">Sensor {result.location_id} · {result.origin_utc}</h2>
      <p className="break-words">Model: {result.model_id}. Version: {result.model_version}.</p>
      <p>Recorded data period: {result.period.start_utc} to {result.period.end_utc} (end exclusive). Unit: {unit}.</p>
      <p><DataLabelBadge label="observed" /> History is recorded sensor {metric}. <DataLabelBadge label="forecast_replay" /> Forecasts use frozen models. Missing values stay missing.</p>
      {flow && <aside className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700" aria-label="Flow data licence and limitations">
        <p><strong>LargeST 2019 licence:</strong> <a className="underline" href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a> (noncommercial use).</p>
        <p className="mt-1">Historical replay for SR-87 northbound only. Accuracy varies by station and horizon, and recorded zero counts can be unreliable. Live traffic, other corridors, and the effects of closures or incidents are outside this evaluation.</p>
        <p className="mt-1">The held-out period includes Thanksgiving and Christmas. The repeated autumn hour remains unresolved.</p>
      </aside>}
      <TimeSeriesChart title={`${title} history and forecast (UTC)`} unit={unit} label="forecast_replay" history={result.history}
        forecast={result.horizons_min.map((h, i) => ({ timestamp_utc: new Date(Date.parse(result.origin_utc) + h * 60_000).toISOString(), value: result.values[i] }))} />
      <table className="w-full text-left text-sm"><caption className="text-left font-semibold">Forecast replay · {metric} in {unit}</caption>
        <thead><tr><th scope="col">Horizon (minutes)</th><th scope="col">Target time (UTC)</th><th scope="col">{title} ({unit})</th></tr></thead>
        <tbody>{result.horizons_min.map((h, i) => <tr key={h}><th scope="row">+{h}</th><td>{new Date(Date.parse(result.origin_utc) + h * 60_000).toISOString()}</td><td>{result.values[i].toFixed(2)}</td></tr>)}</tbody>
      </table>
    </section>}
  </div>;
}
