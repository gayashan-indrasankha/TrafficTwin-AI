"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { clock, countTable, versionName, words } from "@/components/cctv/format";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { getVideoAccuracy, videoReplayUrl, type VideoAccuracy } from "@/lib/api/client";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";

const card = "space-y-4 rounded-2xl border border-slate-200 bg-white p-6";
const cell = "px-3 py-2 text-right tabular-nums";

function Replay({ id }: { id: string }) {
  const [failed, setFailed] = useState(false);
  if (failed) return <ErrorState message="The replay is not on this computer or cannot be played." />;
  return (
    <video controls preload="metadata" className="w-full rounded-xl bg-slate-900" aria-label="Replay with boxes and counting lines"
      src={videoReplayUrl(id)} onError={() => setFailed(true)} />
  );
}

function Counts({ analysis }: { analysis: VideoAnalysis }) {
  const { classes, rows } = countTable(analysis.counts);
  return (
    <section aria-label="Counts" className={card}>
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="font-semibold">Counts by time, direction and type</h2>
        <DataLabelBadge label={analysis.label} />
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-slate-600">
            <tr>
              <th scope="col" className="px-3 py-2 text-left">Time in clip</th>
              <th scope="col" className="px-3 py-2 text-left">Line and direction</th>
              {classes.map((name) => <th key={name} scope="col" className={cell}>{words(name)}</th>)}
              <th scope="col" className={cell}>All</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.start_s} ${row.zone_id} ${row.direction}`} className="border-t border-slate-100">
                <td className="px-3 py-2">{clock(row.start_s)}–{clock(row.end_s)}</td>
                <td className="px-3 py-2">{words(row.zone_id)}, {row.direction}</td>
                {classes.map((name) => <td key={name} className={cell}>{row.counts[name] ?? "–"}</td>)}
                <td className={`${cell} font-semibold`}>{row.total}</td>
              </tr>
            ))}
            {!rows.length ? <tr><td colSpan={classes.length + 3} className="px-3 py-2">No vehicle crossed a line.</td></tr> : null}
          </tbody>
        </table>
      </div>
      <p className="text-sm text-slate-600">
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
    <section aria-label="Accuracy of this run" className={card}>
      <h2 className="font-semibold">This run against the count by a person</h2>
      {error ? <ErrorState message={error} /> : null}
      {!accuracy && !error ? <LoadingState message="Loading the comparison…" /> : null}
      {accuracy ? (
        <>
          <dl className="grid gap-4 sm:grid-cols-4">
            <div><dt className="text-sm text-slate-600">Counted by a person <DataLabelBadge label={accuracy.manual_label} /></dt>
              <dd className="text-2xl font-semibold tabular-nums">{accuracy.manual_total}</dd></div>
            <div><dt className="text-sm text-slate-600">Counted by the model <DataLabelBadge label={accuracy.detected_label} /></dt>
              <dd className="text-2xl font-semibold tabular-nums">{accuracy.detected_total}</dd></div>
            <div><dt className="text-sm text-slate-600">Wrong per {accuracy.interval_s} s and direction, all vehicles <DataLabelBadge label={accuracy.detected_label} /></dt>
              <dd className="text-2xl font-semibold tabular-nums">{accuracy.mae.toFixed(2)}</dd></div>
            <div><dt className="text-sm text-slate-600">Wrong per {accuracy.interval_s} s and direction, by type <DataLabelBadge label={accuracy.detected_label} /></dt>
              <dd className="text-2xl font-semibold tabular-nums">{accuracy.mae_by_type.toFixed(2)}</dd></div>
          </dl>
          <div className="h-72 w-full" role="img" aria-label="Vehicles per interval, by a person and by the model">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={bars}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" fontSize={11} />
                <YAxis allowDecimals={false} label={{ value: "vehicles", angle: -90, position: "insideLeft" }} />
                <Tooltip />
                <Legend />
                <Bar name={person} dataKey="manual" fill="#047857" isAnimationActive={false} />
                <Bar name={model} dataKey="detected" fill="#b45309" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <table className="w-full text-sm">
            <thead className="text-slate-600"><tr>
              <th scope="col" className="px-3 py-2 text-left">Type</th>
              <th scope="col" className={cell}>{person}</th><th scope="col" className={cell}>{model}</th>
              <th scope="col" className={cell}>Wrong per {accuracy.interval_s} s and direction</th>
            </tr></thead>
            <tbody>{accuracy.types.map((item) => (
              <tr key={item.class} className="border-t border-slate-100">
                <th scope="row" className="px-3 py-2 text-left font-normal">{words(item.class)}</th>
                <td className={cell}>{item.manual}</td><td className={cell}>{item.detected}</td>
                <td className={cell}>{item.mae.toFixed(2)}</td>
              </tr>))}
            </tbody>
          </table>
          <p className="text-sm text-slate-600">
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
      <section aria-label="Replay" className={card}>
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="font-semibold">Replay</h2>
          <DataLabelBadge label={analysis.label} />
          <span className="break-all text-xs text-slate-500">{analysis.analysis_id}</span>
        </div>
        <Replay id={analysis.analysis_id} />
        <p className="text-sm text-slate-600">
          Faces and number plates may be visible. Use the replay on this computer only and do not share it.
        </p>
      </section>
      <Counts analysis={analysis} />
      <Accuracy id={analysis.analysis_id} />
    </>
  );
}
