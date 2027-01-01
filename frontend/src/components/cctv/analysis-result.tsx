"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { clock, countTable, panel, versionName, words } from "@/components/cctv/format";
import { axisStyle, tooltipStyle } from "@/components/charts/shared-charts";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { getVideoAccuracy, type VideoAccuracy } from "@/lib/api/client";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";

const cell = "num";

function Counts({ analysis }: { analysis: VideoAnalysis }) {
  const { classes, rows } = countTable(analysis.counts);
  return (
    <section aria-label="Counts" className={panel}>
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-base font-bold">Counts by time, direction and type</h2>
        <DataLabelBadge label={analysis.label} />
      </div>
      <div className="-mx-5 overflow-x-auto">
        <table className="data-table">
          <thead>
            <tr>
              <th scope="col">Time in clip</th>
              <th scope="col">Line and direction</th>
              {classes.map((name) => <th key={name} scope="col" className={cell}>{words(name)}</th>)}
              <th scope="col" className={cell}>All</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.start_s} ${row.zone_id} ${row.direction}`}>
                <td>{clock(row.start_s)}–{clock(row.end_s)}</td>
                <td>{words(row.zone_id)}, {row.direction}</td>
                {classes.map((name) => <td key={name} className={cell}>{row.counts[name] ?? "–"}</td>)}
                <td className={`${cell} font-semibold`}>{row.total}</td>
              </tr>
            ))}
            {!rows.length ? <tr><td colSpan={classes.length + 3}>No vehicle crossed a line.</td></tr> : null}
          </tbody>
        </table>
      </div>
      <p className="text-sm text-muted">
        {versionName(analysis.model_id)}, {analysis.processing_fps} frames per second on this computer.
      </p>
    </section>
  );
}

function Accuracy({ id }: { id: string }) {
  const [accuracy, setAccuracy] = useState<VideoAccuracy | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    getVideoAccuracy(id, controller.signal)
      .then((data) => { if (!controller.signal.aborted) setAccuracy(data); })
      .catch((cause) => {
        if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "The comparison is not available.");
      });
    return () => controller.abort();
  }, [id]);

  const person = accuracy ? `Person (${words(accuracy.manual_label)})` : "";
  const model = accuracy ? `Model (${words(accuracy.detected_label)})` : "";
  const bars = accuracy?.intervals.map((item) => ({
    name: `${clock(item.start_s)} ${words(item.zone_id)}`, manual: item.manual, detected: item.detected,
  }));
  return (
    <section aria-label="Accuracy of this run" className={panel}>
      <h2 className="text-base font-bold">This run against the count by a person</h2>
      {error ? <ErrorState message={error} /> : null}
      {!accuracy && !error ? <LoadingState message="Loading the comparison…" /> : null}
      {accuracy ? (
        <>
          <dl className="grid gap-4 sm:grid-cols-4">
            <div><dt className="text-sm text-muted">Counted by a person <DataLabelBadge label={accuracy.manual_label} /></dt>
              <dd className="text-3xl font-extrabold tabular-nums">{accuracy.manual_total}</dd></div>
            <div><dt className="text-sm text-muted">Counted by the model <DataLabelBadge label={accuracy.detected_label} /></dt>
              <dd className="text-3xl font-extrabold tabular-nums">{accuracy.detected_total}</dd></div>
            <div><dt className="text-sm text-muted">Wrong per {accuracy.interval_s} s and direction, all vehicles <DataLabelBadge label={accuracy.detected_label} /></dt>
              <dd className="text-3xl font-extrabold tabular-nums">{accuracy.mae.toFixed(2)}</dd></div>
            <div><dt className="text-sm text-muted">Wrong per {accuracy.interval_s} s and direction, by type <DataLabelBadge label={accuracy.detected_label} /></dt>
              <dd className="text-3xl font-extrabold tabular-nums">{accuracy.mae_by_type.toFixed(2)}</dd></div>
          </dl>
          <div className="h-72 w-full" role="img" aria-label="Vehicles per interval, by a person and by the model">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={bars}>
                <CartesianGrid vertical={false} stroke="var(--line)" />
                <XAxis dataKey="name" {...axisStyle} />
                <YAxis allowDecimals={false} {...axisStyle} axisLine={false} label={{ value: "vehicles", fill: "var(--muted)", angle: -90, position: "insideLeft" }} />
                <Tooltip {...tooltipStyle} />
                <Legend iconType="square" formatter={(name) => <span className="text-sm text-ink">{name}</span>} />
                <Bar name={person} dataKey="manual" fill="var(--observed)" isAnimationActive={false} />
                <Bar name={model} dataKey="detected" fill="var(--ml-estimate)" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="-mx-5 overflow-x-auto">
            <table className="data-table">
              <thead><tr>
                <th scope="col">Type</th>
                <th scope="col" className={cell}>{person}</th><th scope="col" className={cell}>{model}</th>
                <th scope="col" className={cell}>Wrong per {accuracy.interval_s} s and direction</th>
              </tr></thead>
              <tbody>{accuracy.types.map((item) => (
                <tr key={item.class}>
                  <th scope="row">{words(item.class)}</th>
                  <td className={cell}>{item.manual}</td><td className={cell}>{item.detected}</td>
                  <td className={cell}>{item.mae.toFixed(2)}</td>
                </tr>))}
              </tbody>
            </table>
          </div>
          <p className="text-sm text-muted">
            Equal totals can hide errors: a missed vehicle and an extra one cancel out. That is why the error per interval matters more.
          </p>
        </>
      ) : null}
    </section>
  );
}

export function AnalysisResult({ analysis }: { analysis: VideoAnalysis }) {
  return (
    <>
      <Counts analysis={analysis} />
      <Accuracy id={analysis.analysis_id} />
    </>
  );
}
