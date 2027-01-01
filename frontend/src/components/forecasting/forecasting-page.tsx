"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { TimeSeriesChart } from "@/components/charts/shared-charts";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { PageHeader } from "@/components/shell/page-header";
import { StationStrip } from "@/components/map/station-strip";
import { Button } from "@/components/ui/button";
import { Segmented } from "@/components/ui/segmented";
import {
  createFlowForecast, createSpeedForecast, getFlowForecastOptions, getSpeedForecastOptions,
  type FlowForecastOptions, type SpeedForecastOptions,
} from "@/lib/api/client";
import type { ForecastResult } from "@/lib/contracts/ForecastResult";
import { SensorMap } from "./sensor-map";

export function ForecastingPage() {
  const [metric, setMetric] = useState<"speed" | "flow">("speed");
  const views = <Segmented name="Forecast metrics" value={metric} onChange={setMetric} options={[{ id: "speed", text: "Speed" }, { id: "flow", text: "Flow" }]} />;
  return <ForecastReplay key={metric} metric={metric} views={views} />;
}

function ForecastReplay({ metric, views }: { metric: "speed" | "flow"; views: ReactNode }) {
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

  const speedSensors = options && "scheme" in options ? options.sensors : null;
  const target = (minutes: number) => new Date(Date.parse(result!.origin_utc) + minutes * 60_000).toISOString();
  const last = result?.history.findLast((point) => point.value !== null)?.value ?? null;
  const shortUnit = flow ? "veh / 5 min" : "km/h";

  return <div className="space-y-5">
    <PageHeader title={`${title} forecasting`} place="bay-area" actions={views}>
      Go back to a moment in the recorded data and see what the model would have forecast for the next hour.
    </PageHeader>
    {error && <ErrorState message={error} />}
    {!options && !error && <LoadingState message={`Loading ${metric} replay options…`} />}
    {options && <>
      <div className={speedSensors ? "grid gap-5 lg:grid-cols-[minmax(0,1fr)_21rem]" : "space-y-5"}>
        {speedSensors ? <SensorMap sensors={speedSensors} selected={sensor} onSelect={selectSensor} /> : (
          <section aria-label="Flow stations" className="panel p-5">
            <h2 className="mb-3 font-bold">Stations from south to north</h2>
            <StationStrip stations={options.sensors.map((item) => item.location_id)} selected={sensor} onSelect={selectSensor} />
          </section>
        )}
        <form onSubmit={forecast} className={speedSensors ? "panel flex flex-col" : "panel"}>
          <div className="panel-head"><h2 className="text-base font-bold">Choose a moment</h2><DataLabelBadge label="forecast_replay" /></div>
          <div className={speedSensors ? "flex flex-1 flex-col gap-5 p-5" : "grid items-end gap-5 p-5 sm:grid-cols-[14rem_16rem_auto]"}>
            <label className="block text-sm font-semibold">{title} sensor
              <select className="control mt-1.5 font-normal" value={sensor} onChange={(e) => selectSensor(e.target.value)}>
                {options.sensors.map((s) => <option key={s.location_id} value={s.location_id}>Sensor {s.location_id}</option>)}
              </select>
            </label>
            <label className="block text-sm font-semibold">Forecast origin (UTC)
              <input className="control mt-1.5 font-normal tabular-nums" type="datetime-local" required step={300}
                min={options.test_start_utc.slice(0, 16)} max={new Date(Date.parse(options.test_end_utc_exclusive) - 300_000).toISOString().slice(0, 16)}
                value={origin} onChange={(e) => { clearResult(); setOrigin(e.target.value); }} />
            </label>
            <Button type="submit" disabled={pending || !sensor} className={speedSensors ? "w-full" : "sm:justify-self-start"}>{pending ? "Loading forecast…" : `Show ${metric} forecast`}</Button>
            <div className={speedSensors ? "mt-auto space-y-2 border-t border-line pt-4 text-[0.8125rem] text-muted" : "space-y-1 text-[0.8125rem] text-muted sm:col-span-3"}>
              <p>You can choose every five minutes from {options.test_start_utc.slice(0, 10)} to {options.test_end_utc_exclusive.slice(0, 10)}. The model did not see this period in training.</p>
              <p>Source: <a className="link font-medium" href={options.source_url}>{flow ? "LargeST" : "PEMS-BAY"}</a> ({options.licence}). Dataset: <span>{options.dataset_id}</span>.{speedSensors && "scheme" in options ? ` Split: ${options.scheme}.` : ""}</p>
            </div>
          </div>
        </form>
      </div>
      {pending && <LoadingState message={`Loading frozen ${metric} models…`} />}
      {!result && !pending && !error && <div className="panel grid divide-line max-sm:divide-y sm:grid-cols-3 sm:divide-x">
        {[15, 30, 60].map((minutes) => <div key={minutes} className="px-5 py-4 text-muted"><p className="text-sm">In {minutes} minutes</p><p className="mt-0.5 text-[2rem] font-extrabold leading-tight">–</p></div>)}
        <p className="border-t border-line px-5 py-3.5 text-sm text-muted sm:col-span-3">The forecast appears here. If readings before the chosen moment are missing, you see a message. Gaps are never filled.</p>
      </div>}
    </>}
    {result && <section aria-label={`${title} forecast result`} className="space-y-5">
      <div className="panel">
        <div className="panel-head"><h2 className="text-base font-bold">Sensor {result.location_id}, next hour</h2><DataLabelBadge label="forecast_replay" />
          <span className="text-sm tabular-nums text-muted sm:ml-auto">from {result.origin_utc.slice(0, 16).replace("T", " ")} UTC</span></div>
        <div className="grid divide-line max-sm:divide-y sm:grid-cols-3 sm:divide-x">
          {result.horizons_min.map((h, i) => {
            const change = last === null ? null : result.values[i] - last;
            return <div key={h} className="px-5 py-4">
              <p className="text-sm text-muted">In {h} minutes</p>
              <p className="mt-0.5 text-[2rem] font-extrabold leading-tight tracking-[-0.01em] tabular-nums">{result.values[i].toFixed(1)}<span className="ml-1.5 text-base font-bold text-muted">{shortUnit}</span></p>
              {change !== null && <p className="text-sm text-muted">{change < 0 ? "−" : "+"}{Math.abs(change).toFixed(1)} from the last reading</p>}
            </div>;
          })}
        </div>
      </div>
      <TimeSeriesChart title={`${title} history and forecast (UTC)`} unit={unit} label="forecast_replay" history={result.history}
        forecast={result.horizons_min.map((h, i) => ({ timestamp_utc: target(h), value: result.values[i] }))} />
      <div className="grid items-start gap-5 lg:grid-cols-2">
        <div className="panel overflow-x-auto">
          <table className="data-table"><caption className="px-5 pb-1 pt-4 text-left text-base font-bold">Forecast values</caption>
            <thead><tr><th scope="col">Minutes ahead</th><th scope="col">Target time (UTC)</th><th scope="col" className="num">{title} ({unit})</th></tr></thead>
            <tbody>{result.horizons_min.map((h, i) => <tr key={h}><th scope="row">+{h}</th><td>{target(h).slice(0, 16).replace("T", " ")}</td><td className="num">{result.values[i].toFixed(2)}</td></tr>)}</tbody>
          </table>
        </div>
        <div className="panel space-y-2.5 p-5 text-sm">
          <h3 className="text-base font-bold">About these numbers</h3>
          <p><DataLabelBadge label="observed" /> History is recorded sensor {metric}. Missing values stay missing.</p>
          <p className="break-words">Model: {result.model_id}. Version: {result.model_version}.</p>
          <p>Recorded data period: {result.period.start_utc} to {result.period.end_utc} (end exclusive). Unit: {unit}.</p>
        </div>
      </div>
      {flow && <aside className="panel space-y-1.5 border-l-4 border-l-[#eda52f] px-5 py-4 text-sm" aria-label="Flow data licence and limitations">
        <p><strong>LargeST 2019 licence:</strong> <a className="link" href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a> (noncommercial use).</p>
        <p>Historical replay for SR-87 northbound only. Accuracy varies by station and horizon, and recorded zero counts can be unreliable. Live traffic, other corridors, and the effects of closures or incidents are outside this evaluation.</p>
        <p>The held-out period includes Thanksgiving and Christmas. The repeated autumn hour remains unresolved.</p>
      </aside>}
    </section>}
  </div>;
}
