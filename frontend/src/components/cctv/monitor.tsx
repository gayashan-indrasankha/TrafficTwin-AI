"use client";

import { useRef, useState, type ReactNode } from "react";
import { Bike, Bus, Car, CarTaxiFront, CircleHelp, Truck, Video, type LucideIcon } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { clock, countSummary, panel, versionName, words } from "@/components/cctv/format";
import { axisStyle, tooltipStyle } from "@/components/charts/shared-charts";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState } from "@/components/status/feedback";
import { videoReplayUrl } from "@/lib/api/client";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";
import { cn } from "@/lib/utils";

// One fixed colour per type, checked for colour blindness in both themes. `box` is the same colour for drawing on the video.
const kinds: Record<string, { color: string; box: string; icon: LucideIcon }> = {
  car: { color: "var(--car)", box: "#338ced", icon: Car },
  three_wheeler: { color: "var(--three-wheeler)", box: "#e76624", icon: CarTaxiFront },
  motorcycle: { color: "var(--motorcycle)", box: "#00a888", icon: Bike },
  bus: { color: "var(--bus)", box: "#d28e05", icon: Bus },
  truck: { color: "var(--truck)", box: "#e24d8b", icon: Truck },
  other: { color: "var(--other)", box: "#0aac23", icon: CircleHelp },
};
export const look = (kind: string) => kinds[kind] ?? kinds.other;
const percent = (count: number, total: number) => (total ? `${((count / total) * 100).toFixed(0)}%` : "–");

function Legend({ classes }: { classes: string[] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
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
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_20rem]">
      {children}

      <section aria-label="Count summary" className={panel}>
        <div className="flex items-center justify-between gap-3"><h2 className="text-base font-bold">Count summary</h2>{label}</div>
        <div>
          <p className="text-sm text-muted">Vehicles counted{intervals.length ? `, ${clock(first)}–${clock(intervals[intervals.length - 1].end_s)}` : ""}</p>
          <p className="text-4xl font-extrabold tracking-[-0.01em] tabular-nums">{counts.length ? total : "–"}</p>
        </div>
        {!counts.length && <ul aria-label="Vehicle types that can be counted" className="space-y-2">
          {Object.entries(kinds).map(([kind, { color, icon: Icon }]) => (
            <li key={kind} className="flex items-center gap-3 rounded-[2px] border-l-4 bg-sunken px-3 py-2 text-sm" style={{ borderColor: color }}>
              <Icon aria-hidden="true" className="size-4 text-muted" />
              <span className="first-letter:uppercase">{words(kind)}</span>
              <span className="ml-auto text-muted">–</span>
            </li>
          ))}
        </ul>}
        <ul className="space-y-2">
          {types.map((item) => {
            const { color, icon: Icon } = look(item.kind);
            return (
              <li key={item.kind} className="flex items-center gap-3 rounded-[2px] border-l-4 bg-sunken px-3 py-2 text-sm" style={{ borderColor: color }}>
                <Icon aria-hidden="true" className="size-4 text-muted" />
                <span className="first-letter:uppercase">{words(item.kind)}</span>
                <span className="ml-auto font-semibold tabular-nums">{item.count}</span>
                <span className="w-10 text-right text-xs tabular-nums text-muted">{percent(item.count, total)}</span>
              </li>
            );
          })}
        </ul>
        <dl className="grid grid-cols-2 gap-2">
          {routes.map((item) => (
            <div key={`${item.zone_id} ${item.direction}`} className="rounded-[2px] bg-sunken p-3">
              <dt className="text-xs text-muted"><span className="block first-letter:uppercase">{words(item.zone_id)}</span>{item.direction}</dt>
              <dd className="text-xl font-semibold tabular-nums">{item.count}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section aria-label="Traffic flow" className={panel}>
        <div className="flex flex-wrap items-center gap-3"><h2 className="text-base font-bold">Traffic flow</h2>{label}
          <span className="text-xs text-muted">Vehicles per {counts[0]?.interval_s ?? 15} s, by time in the clip</span></div>
        <Legend classes={used.map((item) => item.kind)} />
        <div className="relative h-64 w-full" role="img" aria-label="Traffic flow by vehicle type">
          {!used.length && <p className="absolute inset-0 flex items-center justify-center text-sm text-muted">The bars appear when vehicles are counted.</p>}
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={intervals.map((item) => ({ name: `${clock(item.start_s)}–${clock(item.end_s)}`, ...item.counts }))} margin={{ left: -16 }}>
              <CartesianGrid vertical={false} stroke="var(--line)" />
              <XAxis dataKey="name" {...axisStyle} />
              <YAxis allowDecimals={false} {...axisStyle} axisLine={false} />
              <Tooltip {...tooltipStyle} />
              {used.map((item) => (
                <Bar key={item.kind} name={words(item.kind)} dataKey={item.kind} stackId="type" maxBarSize={56} fill={look(item.kind).color}
                  stroke="var(--surface)" strokeWidth={2} isAnimationActive={false} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section aria-label="Vehicle types" className={panel}>
        <div className="flex items-center justify-between gap-3"><h2 className="text-base font-bold">Vehicle types</h2>{label}</div>
        <div className="relative h-48" role="img" aria-label="Share of each vehicle type">
          {!used.length && <span aria-hidden="true" className="absolute left-1/2 top-1/2 size-44 -translate-1/2 rounded-full border-[1.85rem] border-sunken" />}
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={used.map((item) => ({ name: words(item.kind), value: item.count }))} dataKey="value" innerRadius="66%" outerRadius="96%"
                startAngle={90} endAngle={-270} stroke="var(--surface)" strokeWidth={2} isAnimationActive={false}>
                {used.map((item) => <Cell key={item.kind} fill={look(item.kind).color} />)}
              </Pie>
              <Tooltip {...tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
          <p className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-2xl font-bold tabular-nums">{counts.length ? total : "–"}</span><span className="text-xs text-muted">vehicles</span>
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
    <section aria-label="Replay" className="panel overflow-hidden">
      <div className="panel-head">
        <h2 className="flex items-center gap-2 text-base font-bold"><Video aria-hidden="true" className="size-4 text-link" />Replay</h2>
        <span className="rounded-[3px] border border-line-strong px-1.5 py-0.5 text-xs font-semibold">Recorded, not live</span>
        <DataLabelBadge label={analysis.label} />
        <span className="ml-auto text-xs text-muted">{analysis.clip_id}, {versionName(analysis.model_id)}</span>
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
                "min-w-24 flex-1 rounded-control border px-3 py-2 text-left transition-colors",
                index === playing ? "border-brand bg-brand-soft" : "border-line enabled:hover:bg-sunken",
              )}>
              <span className="block text-xs tabular-nums text-muted">{clock(item.start_s)}–{clock(item.end_s)}</span>{" "}
              <span className="text-sm font-semibold tabular-nums">{item.total} vehicles</span>
            </button>
          ))}
        </div>
      ) : null}
      <p className="border-t border-line px-4 py-3 text-xs text-muted">
        Faces and number plates may be visible. Use the replay on this computer only and do not share it.
      </p>
    </section>
  );
}
