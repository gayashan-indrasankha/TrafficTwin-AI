"use client";

import { useEffect, useMemo, useState } from "react";

import { ComparisonBarChart } from "@/components/charts/shared-charts";
import { SensorMap } from "@/components/forecasting/sensor-map";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { getCalibration, getCalibrationEvidence, type CalibrationEvidence } from "@/lib/api/client";
import type { CalibrationResult } from "@/lib/contracts/CalibrationResult";

const metrics = [
  { key: "count_mae", title: "Mean absolute count error", unit: "vehicles per station-hour" },
  { key: "count_rmse", title: "Root mean square count error", unit: "vehicles per station-hour" },
  { key: "geh", title: "Mean GEH", unit: "GEH" },
] as const;

const format = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const percent = new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 2 });

function parameterDisplay(key: string, value: number) {
  if (key === "base_vph") return { name: "Base demand", text: `${value.toLocaleString("en-US")} vehicles/hour` };
  if (key === "bypass_fraction") return { name: "Bypass share", text: percent.format(value) };
  const hour = /^multiplier_(\d{2})_pacific$/.exec(key)?.[1];
  if (hour) return { name: `Demand multiplier at ${hour}:00 Pacific`, text: `${value}×` };
  return { name: key, text: value.toLocaleString("en-US") };
}

export function CalibrationPage() {
  const [data, setData] = useState<{ result: CalibrationResult; evidence: CalibrationEvidence }>();
  const [error, setError] = useState("");
  const [sensorId, selectSensor] = useState("");
  const sites = data?.evidence.sites;
  const sensors = useMemo(() => sites?.map(({ sensor_id, latitude, longitude }) => ({
    location_id: sensor_id, latitude, longitude,
  })) ?? [], [sites]);
  const selected = sites?.find((site) => site.sensor_id === sensorId);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([getCalibration(controller.signal), getCalibrationEvidence(controller.signal)])
      .then(([result, evidence]) => {
        if (controller.signal.aborted) return;
        setData({ result, evidence });
        selectSensor(evidence.sites[0]?.sensor_id ?? "");
      })
      .catch((issue: unknown) => {
        if (!controller.signal.aborted) setError(issue instanceof Error ? issue.message : "Calibration evidence unavailable.");
      });
    return () => controller.abort();
  }, []);

  return <div className="space-y-6">
    <header className="space-y-2">
      <h1 className="text-3xl font-bold">SUMO &amp; Calibration</h1>
      <p className="text-slate-600">SR-87 northbound hourly count calibration from saved TT-043 results.</p>
    </header>
    {error && <ErrorState message={error} />}
    {!data && !error && <LoadingState message="Loading saved calibration results…" />}
    {data && <>
      <section aria-labelledby="calibration-fit" className="space-y-3 rounded-xl border bg-white p-4">
        <h2 id="calibration-fit" className="text-xl font-semibold">Fitted parameters</h2>
        <p className="text-sm text-slate-600">
          Fit window (UTC) <time>{data.result.fit_window.start_utc}</time> to <time>{data.result.fit_window.end_utc}</time> (end exclusive).
        </p>
        <dl className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(data.result.params).map(([key, value]) => {
            const { name, text } = parameterDisplay(key, value);
            return <div key={key} className="rounded-lg bg-slate-50 p-3">
              <dt className="font-medium text-slate-700">{name}</dt><dd className="font-semibold text-slate-950">{text}</dd>
            </div>;
          })}
        </dl>
      </section>
      <section aria-labelledby="calibration-comparison" className="space-y-4">
        <h2 id="calibration-comparison" className="text-xl font-semibold">Held-out comparison</h2>
        <p className="flex flex-wrap items-center gap-2 text-sm">
          <DataLabelBadge label={data.result.label} /> SUMO counts compared with
          <DataLabelBadge label={data.result.data_label} /> LargeST counts on {data.evidence.temporal_n} matched station-hours.
        </p>
        <p className="text-sm text-slate-600">
          Evaluation window (UTC) {data.result.holdout_window.start_utc} to {data.result.holdout_window.end_utc} (end exclusive).
          The comparison uses 07:00, 08:00, 16:00 and 17:00 Pacific hour starts.
        </p>
        <div className="grid gap-4 xl:grid-cols-3">
          {metrics.map(({ key, title, unit }) =>
            <ComparisonBarChart key={key} title={title} unit={unit} items={[
              { name: "Uncalibrated", value: Number(data.result.metrics.uncalibrated[key].toFixed(2)), label: data.result.label },
              { name: "Calibrated", value: Number(data.result.metrics.calibrated[key].toFixed(2)), label: data.result.label },
            ]} />
          )}
        </div>
        <p className="text-sm text-slate-600">Lower errors are better. These results measure hourly count agreement on this holdout. Absolute errors remain substantial.</p>
      </section>

      <aside className="space-y-2 rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950" aria-labelledby="lane-mismatch">
        <h2 id="lane-mismatch" className="font-semibold">Calibration worsened at two lane-mismatch stations</h2>
        <p>
          Stations {data.evidence.lane_mismatch.sensor_ids.join(" and ")} report two observed lanes and map to three SUMO lanes.
          Across their {data.evidence.lane_mismatch.n} held-out station-hours, pooled MAE rose from{" "}
          <strong>{format.format(data.evidence.lane_mismatch.count_mae.uncalibrated)}</strong> to{" "}
          <strong>{format.format(data.evidence.lane_mismatch.count_mae.calibrated)}</strong> vehicles per station-hour.
        </p>
      </aside>

      <section aria-labelledby="detector-mapping" className="space-y-4">
        <h2 id="detector-mapping" className="text-xl font-semibold">Station-to-edge mapping</h2>
        <SensorMap sensors={sensors} selected={sensorId} onSelect={selectSensor} name="SR-87 calibration detector map"
          attribution="LargeST stations projected onto their SUMO edges. LargeST metadata licence CC BY-NC 4.0." />
        <label className="flex flex-wrap items-center gap-3 text-sm font-medium">
          Mapped station
          <select className="rounded border p-2" value={sensorId} onChange={(event) => selectSensor(event.target.value)}>
            {data.evidence.sites.map((site) => <option key={site.sensor_id} value={site.sensor_id}>{site.sensor_id}</option>)}
          </select>
        </label>
        {selected && <dl className="grid grid-cols-2 gap-2 rounded-lg border bg-white p-4 text-sm sm:grid-cols-3" aria-label="Selected station mapping">
          <div><dt className="font-semibold">SUMO edge</dt><dd className="break-words">{selected.edge_id}</dd></div>
          <div><dt className="font-semibold">Observed lanes</dt><dd>{selected.reported_lanes}</dd></div>
          <div><dt className="font-semibold">Mapped lanes</dt><dd>{selected.map_lanes}</dd></div>
        </dl>}
      </section>
    </>}
  </div>;
}
