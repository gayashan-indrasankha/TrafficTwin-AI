"use client";

import { useRef, useState, type ReactNode } from "react";
import { Bike, Bus, Car, CarTaxiFront, CircleHelp, Truck, Video, type LucideIcon } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { clock, countSummary, panel, tooltipStyle, versionName, words } from "@/components/cctv/format";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState } from "@/components/status/feedback";
import { videoReplayUrl } from "@/lib/api/client";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";
import { cn } from "@/lib/utils";

// One fixed colour per type, checked for colour blindness on the dark panels. The replay has its own box colours.
const kinds: Record<string, { color: string; icon: LucideIcon }> = {
  car: { color: "#338ced", icon: Car },
  three_wheeler: { color: "#e76624", icon: CarTaxiFront },
  motorcycle: { color: "#00a888", icon: Bike },
  bus: { color: "#d28e05", icon: Bus },
  truck: { color: "#e24d8b", icon: Truck },
  other: { color: "#0aac23", icon: CircleHelp },
};
export const look = (kind: string) => kinds[kind] ?? kinds.other;
const percent = (count: number, total: number) => (total ? `${((count / total) * 100).toFixed(0)}%` : "–");

function Legend({ classes }: { classes: string[] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-300">
      {classes.map((kind) => (
        <li key={kind} className="flex items-center gap-1.5">
          <span aria-hidden="true" className="size-2.5 rounded-sm" style={{ background: look(kind).color }} />{words(kind)}
        </li>
      ))}
    </ul>
  );
}

/** A video on the left, with the counts that belong to it beside and below it. */
export function CountPanels({ counts, label: source, children }: {
  counts: VideoAnalysis["counts"]; label: VideoAnalysis["label"]; children: ReactNode;
}) {
  const { total, types, routes, intervals } = countSummary(counts);
  const first = intervals[0]?.start_s ?? 0;
  const used = types.filter((item) => item.count > 0);
  const label = <DataLabelBadge label={source} />;
  return (
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_320px]">
      {children}

      <section aria-label="Count summary" className={panel}>
        <div className="flex items-center justify-between gap-3"><h2 className="font-semibold">Count summary</h2>{label}</div>
        <div>
          <p className="text-sm text-slate-400">Vehicles counted{intervals.length ? `, ${clock(first)}–${clock(intervals[intervals.length - 1].end_s)}` : ""}</p>
          <p className="text-4xl font-bold tabular-nums">{counts.length ? total : "–"}</p>
        </div>
        <ul className="space-y-2">
          {types.map((item) => {
            const { color, icon: Icon } = look(item.kind);
            return (
              <li key={item.kind} className="flex items-center gap-3 rounded-lg border-l-4 bg-slate-800/50 px-3 py-2 text-sm" style={{ borderColor: color }}>
                <Icon aria-hidden="true" className="size-4 text-slate-300" />
                <span className="first-letter:uppercase">{words(item.kind)}</span>
                <span className="ml-auto font-semibold tabular-nums">{item.count}</span>
                <span className="w-10 text-right text-xs tabular-nums text-slate-400">{percent(item.count, total)}</span>
              </li>
            );
          })}
        </ul>
        <dl className="grid grid-cols-2 gap-2">
          {routes.map((item) => (
            <div key={`${item.zone_id} ${item.direction}`} className="rounded-lg bg-slate-800/50 p-3">
              <dt className="text-xs text-slate-400"><span className="block first-letter:uppercase">{words(item.zone_id)}</span>{item.direction}</dt>
              <dd className="text-xl font-semibold tabular-nums">{item.count}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section aria-label="Traffic flow" className={panel}>
        <div className="flex flex-wrap items-center gap-3"><h2 className="font-semibold">Traffic flow</h2>{label}
          <span className="text-xs text-slate-400">Vehicles per {counts[0]?.interval_s ?? 15} s, by time in the clip</span></div>
        <Legend classes={used.map((item) => item.kind)} />
        <div className="h-64 w-full" role="img" aria-label="Traffic flow by vehicle type">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={intervals.map((item) => ({ name: `${clock(item.start_s)}–${clock(item.end_s)}`, ...item.counts }))} margin={{ left: -16 }}>
              <CartesianGrid vertical={false} stroke="#22324a" />
              <XAxis dataKey="name" fontSize={11} stroke="#94a3b8" tickLine={false} />
              <YAxis allowDecimals={false} fontSize={11} stroke="#94a3b8" tickLine={false} axisLine={false} />
              <Tooltip {...tooltipStyle} />
              {used.map((item) => (
                <Bar key={item.kind} name={words(item.kind)} dataKey={item.kind} stackId="type" maxBarSize={56} fill={look(item.kind).color}
                  stroke="#0f1b2d" strokeWidth={2} isAnimationActive={false} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section aria-label="Vehicle types" className={panel}>
        <div className="flex items-center justify-between gap-3"><h2 className="font-semibold">Vehicle types</h2>{label}</div>
        <div className="relative h-48" role="img" aria-label="Share of each vehicle type">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={used.map((item) => ({ name: words(item.kind), value: item.count }))} dataKey="value" innerRadius="66%" outerRadius="96%"
                startAngle={90} endAngle={-270} stroke="#0f1b2d" strokeWidth={2} isAnimationActive={false}>
                {used.map((item) => <Cell key={item.kind} fill={look(item.kind).color} />)}
              </Pie>
              <Tooltip {...tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
          <p className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-2xl font-bold tabular-nums">{counts.length ? total : "–"}</span><span className="text-xs text-slate-400">vehicles</span>
          </p>
        </div>
        <Legend classes={used.map((item) => item.kind)} />
      </section>
    </div>
  );
}

/** The saved replay of one finished count, with a button for each part. */
export function SavedReplay({ analysis }: { analysis: VideoAnalysis }) {
  const video = useRef<HTMLVideoElement>(null);
  const [failed, setFailed] = useState(false);
  const [playing, setPlaying] = useState(0);
  const { intervals } = countSummary(analysis.counts);
  const first = intervals[0]?.start_s ?? 0;

  // The replay starts at the first counted second of the clip.
  function follow() {
    const now = first + (video.current?.currentTime ?? 0);
    const index = intervals.findIndex((item) => now < item.end_s);
    setPlaying(index < 0 ? Math.max(intervals.length - 1, 0) : index);
  }

  function jump(index: number) {
    if (video.current) video.current.currentTime = intervals[index].start_s - first;
    setPlaying(index);
  }

  return (
    <section aria-label="Replay" className={cn(panel, "space-y-0 overflow-hidden p-0")}>
      <div className="flex flex-wrap items-center gap-3 px-4 py-3">
        <h2 className="flex items-center gap-2 font-semibold"><Video aria-hidden="true" className="size-4 text-sky-400" />Replay</h2>
        <span className="rounded-md bg-slate-700/70 px-2 py-1 text-xs font-semibold text-slate-100">Recorded, not live</span>
        <DataLabelBadge label={analysis.label} />
        <span className="ml-auto text-xs text-slate-400">{analysis.clip_id}, {versionName(analysis.model_id)}</span>
      </div>
      {failed ? <div className="p-4"><ErrorState message="The replay is not on this computer or cannot be played." /></div> : (
        <video ref={video} controls muted playsInline preload="metadata" className="aspect-video w-full bg-black"
          aria-label="Replay with boxes and counting lines" src={videoReplayUrl(analysis.analysis_id)}
          onTimeUpdate={follow} onSeeked={follow} onError={() => setFailed(true)} />
      )}
      {intervals.length ? (
        <div role="group" aria-label="Jump to a part of the replay" className="flex gap-2 overflow-x-auto p-4">
          {intervals.map((item, index) => (
            <button key={item.start_s} type="button" disabled={failed} aria-current={index === playing ? "time" : undefined}
              onClick={() => jump(index)}
              className={cn(
                "min-w-24 flex-1 rounded-lg border px-3 py-2 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400",
                index === playing ? "border-sky-400 bg-sky-500/15" : "border-slate-700 bg-slate-800/40 enabled:hover:bg-slate-800",
              )}>
              <span className="block text-xs tabular-nums text-slate-400">{clock(item.start_s)}–{clock(item.end_s)}</span>{" "}
              <span className="text-sm font-semibold tabular-nums">{item.total} vehicles</span>
            </button>
          ))}
        </div>
      ) : null}
      <p className="border-t border-slate-800 px-4 py-3 text-xs text-slate-400">
        Faces and number plates may be visible. Use the replay on this computer only and do not share it.
      </p>
    </section>
  );
}
