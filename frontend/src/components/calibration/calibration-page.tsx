"use client";

import { useEffect, useMemo, useState } from "react";
import { TriangleAlert } from "lucide-react";

import { ComparisonBarChart } from "@/components/charts/shared-charts";
import { SensorMap } from "@/components/forecasting/sensor-map";
import { PageHeader } from "@/components/shell/page-header";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { getCalibration, getCalibrationEvidence, type CalibrationEvidence } from "@/lib/api/client";
import type { CalibrationResult } from "@/lib/contracts/CalibrationResult";

const metrics = [
  { key: "count_mae", title: "Mean absolute error", unit: "vehicles per station-hour" },
  { key: "count_rmse", title: "Root mean square error", unit: "vehicles per station-hour" },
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

  return <div className="space-y-5">
    <PageHeader title="SUMO & Calibration" place="bay-area">
      How close is the simulated freeway to the real one? We adjusted the demand to one week of recorded counts and checked it on the next week.
    </PageHeader>
    {error && <ErrorState message={error} />}
    {!data && !error && <LoadingState message="Loading saved calibration results…" />}
    {data && <>
      <section aria-labelledby="calibration-comparison" className="space-y-4">
        <div>
          <h2 id="calibration-comparison" className="text-xl font-bold">Error on the week that was not used for fitting</h2>
          <p className="mt-1 flex flex-wrap items-center gap-x-1.5 gap-y-1 text-sm">
            <DataLabelBadge label={data.result.label} /> SUMO counts compared with
            <DataLabelBadge label={data.result.data_label} /> LargeST counts on {data.evidence.temporal_n} matched station-hours.
          </p>
        </div>
        <div className="grid gap-5 xl:grid-cols-3">
          {metrics.map(({ key, title, unit }) => {
            const before = data.result.metrics.uncalibrated[key], after = data.result.metrics.calibrated[key];
            const change = (100 * (after - before)) / before;
            return <ComparisonBarChart key={key} title={title} unit={unit} note={`${change < 0 ? "−" : "+"}${Math.abs(change).toFixed(1)}% after calibration`} items={[
              { name: "Uncalibrated", value: Number(before.toFixed(2)), label: data.result.label, reference: true },
              { name: "Calibrated", value: Number(after.toFixed(2)), label: data.result.label },
            ]} />;
          })}
        </div>
        <p className="max-w-4xl text-sm text-muted">
          Lower errors are better. These results measure hourly count agreement on this holdout. Absolute errors remain substantial.
          Evaluation window (UTC) {data.result.holdout_window.start_utc} to {data.result.holdout_window.end_utc} (end exclusive), with the hours that start at 07:00, 08:00, 16:00 and 17:00 Pacific time.
        </p>
      </section>

      <aside className="flex gap-4 rounded-panel border border-closed bg-closed-soft p-5" aria-labelledby="lane-mismatch">
        <TriangleAlert aria-hidden="true" className="mt-0.5 size-5 shrink-0 text-closed" />
        <div className="space-y-1">
          <h2 id="lane-mismatch" className="text-base font-bold">Calibration worsened at two lane-mismatch stations</h2>
          <p className="max-w-4xl text-sm">
            Stations {data.evidence.lane_mismatch.sensor_ids.join(" and ")} report two observed lanes and map to three SUMO lanes.
            Across their {data.evidence.lane_mismatch.n} held-out station-hours, pooled MAE rose from{" "}
            <strong>{format.format(data.evidence.lane_mismatch.count_mae.uncalibrated)}</strong> to{" "}
            <strong>{format.format(data.evidence.lane_mismatch.count_mae.calibrated)}</strong> vehicles per station-hour.
          </p>
        </div>
      </aside>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <SensorMap sensors={sensors} selected={sensorId} onSelect={selectSensor} name="SR-87 calibration detector map"
          attribution="LargeST stations projected onto their SUMO edges. LargeST metadata licence CC BY-NC 4.0." />
        <div className="flex flex-col gap-5">
          <section aria-labelledby="detector-mapping" className="panel space-y-4 p-5">
            <h2 id="detector-mapping" className="text-base font-bold">Station on the simulated road</h2>
            <label className="block text-sm font-semibold">
              Mapped station
              <select className="control mt-1.5 font-normal" value={sensorId} onChange={(event) => selectSensor(event.target.value)}>
                {data.evidence.sites.map((site) => <option key={site.sensor_id} value={site.sensor_id}>{site.sensor_id}</option>)}
              </select>
            </label>
            {selected && <dl className="space-y-1.5 text-sm" aria-label="Selected station mapping">
              {[["SUMO edge", selected.edge_id], ["Observed lanes", selected.reported_lanes], ["Mapped lanes", selected.map_lanes]].map(([name, value]) =>
                <div key={name} className="flex justify-between gap-4"><dt className="text-muted">{name}</dt><dd className="break-words text-right font-bold tabular-nums">{value}</dd></div>)}
            </dl>}
            {selected && selected.reported_lanes !== selected.map_lanes && <p className="text-sm font-semibold text-closed-ink">The number of lanes is different, so this station is harder to match.</p>}
          </section>
          <section aria-labelledby="calibration-fit" className="panel flex-1 p-5">
            <div className="flex items-center gap-3"><h2 id="calibration-fit" className="text-base font-bold">Fitted parameters</h2><DataLabelBadge label={data.result.label} /></div>
            <p className="mt-1 text-[0.8125rem] text-muted">
              Fit window (UTC) <time>{data.result.fit_window.start_utc}</time> to <time>{data.result.fit_window.end_utc}</time> (end exclusive).
            </p>
            <dl className="mt-3 divide-y divide-line text-sm">
              {Object.entries(data.result.params).map(([key, value]) => {
                const { name, text } = parameterDisplay(key, value);
                return <div key={key} className="flex justify-between gap-4 py-1.5"><dt className="text-muted">{name}</dt><dd className="whitespace-nowrap font-bold tabular-nums">{text}</dd></div>;
              })}
            </dl>
          </section>
        </div>
      </div>
    </>}
  </div>;
}
