"use client";

import type { ReactNode } from "react";
import {
  CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";

import { DataLabelBadge, labelColor, type DataLabel } from "@/components/status/data-label-badge";
import { timeSeriesRows, type ForecastPoint, type HistoryPoint } from "./chart-data";

type ChartMeta = { title: string; unit: string; label: DataLabel };

/** Recharts draws the tooltip as HTML, so it can use the colours of the theme. */
export const tooltipStyle = {
  contentStyle: { background: "var(--surface)", border: "1px solid var(--line-strong)", borderRadius: 4, color: "var(--ink)", fontSize: 13, padding: "6px 10px" },
  labelStyle: { fontWeight: 700 }, itemStyle: { color: "var(--ink)", padding: 0 },
  cursor: { stroke: "var(--line-strong)", fill: "var(--line)", fillOpacity: 0.4 },
};
export const axisStyle = { stroke: "var(--line-strong)", tick: { fill: "var(--muted)", fontSize: 12 }, tickLine: false } as const;

export function ChartFrame({ title, unit, label, children, note }: Omit<ChartMeta, "label"> & { label?: DataLabel; children: ReactNode; note?: ReactNode }) {
  return (
    <section className="panel flex flex-col" aria-label={title}>
      <div className="panel-head">
        <h2 className="text-base font-bold leading-snug">{title} <span className="block text-sm font-medium text-muted">({unit})</span></h2>
        {label && <DataLabelBadge label={label} />}
      </div>
      <div className="flex-1 p-4 pr-5">{children}</div>
      {note ? <p className="px-5 pb-4 text-sm text-muted">{note}</p> : null}
    </section>
  );
}

const utcTime = (minute: number) => new Date(minute * 60_000).toISOString().slice(11, 16);
const utcStamp = (minute: number) => `${new Date(minute * 60_000).toISOString().slice(0, 16).replace("T", " ")} UTC`;
const readable = (value: unknown) => (typeof value === "number" ? value.toLocaleString("en-US", { maximumFractionDigits: 2 }) : String(value));

/** A round step, so the axis shows times such as 08:00 and 09:00. */
function timeTicks(first: number, last: number) {
  const step = [5, 10, 15, 30, 60, 120, 180, 240].find((size) => (last - first) / size <= 9) ?? 1440;
  const ticks = [];
  for (let tick = Math.ceil(first / step) * step; tick <= last; tick += step) ticks.push(tick);
  return ticks;
}

export function TimeSeriesChart({ history, forecast, ...meta }: ChartMeta & { history: HistoryPoint[]; forecast?: ForecastPoint[] }) {
  const rows = timeSeriesRows(history, forecast ?? []);
  const dense = rows.length > 60;
  const origin = forecast && history.length ? Date.parse(history[history.length - 1].timestamp_utc) / 60_000 : null;
  const historyColor = labelColor(forecast && meta.label === "forecast_replay" ? "observed" : meta.label);
  return (
    <ChartFrame {...meta}>
      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} accessibilityLayer margin={{ top: 12, right: 12, left: -8, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--line)" />
            <XAxis type="number" dataKey="minute_utc" domain={["dataMin", "dataMax"]} tickFormatter={utcTime} {...axisStyle}
              ticks={rows.length ? timeTicks(rows[0].minute_utc, rows[rows.length - 1].minute_utc) : undefined} />
            <YAxis {...axisStyle} axisLine={false} domain={[0, "auto"]} />
            <Tooltip {...tooltipStyle} labelFormatter={(value) => utcStamp(Number(value))} formatter={(value) => `${readable(value)} ${meta.unit}`} />
            {forecast && <Legend align="right" verticalAlign="top" height={30} iconType="plainline" formatter={(name) => <span className="text-sm font-medium text-ink">{name}</span>} />}
            {origin !== null && <ReferenceLine x={origin} stroke="var(--line-strong)" strokeDasharray="3 3" label={{ value: "Forecast starts", position: "insideTopLeft", fontSize: 12, fill: "var(--muted)" }} />}
            <Line name="History" dataKey="history" stroke={historyColor} strokeWidth={2} dot={dense ? false : { r: 3, fill: historyColor, strokeWidth: 0 }} activeDot={{ r: 5 }} connectNulls={false} isAnimationActive={false} />
            {forecast && <Line name="Forecast" dataKey="forecast" stroke={meta.label === "forecast_replay" ? labelColor("forecast_replay") : "var(--closed)"} strokeWidth={2} strokeDasharray="6 4" connectNulls
              dot={{ r: 4.5, strokeWidth: 2, stroke: "var(--surface)", fill: meta.label === "forecast_replay" ? labelColor("forecast_replay") : "var(--closed)", strokeDasharray: "0" }} isAnimationActive={false} />}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

/** `reference` draws the bar lighter, for the value that the other bars are compared with. */
export type ComparisonItem = { name: string; value: number | null; label: DataLabel; reference?: boolean };

export function ComparisonBarChart({ items, note, ...meta }: Omit<ChartMeta, "label"> & { items: ComparisonItem[]; note?: ReactNode }) {
  const largest = Math.max(...items.map((item) => item.value ?? 0), Number.EPSILON);
  return (
    <ChartFrame {...meta} note={note}>
      <ul className="space-y-4 px-1 py-1" aria-label="Bar values and data labels">
        {items.map((item) => (
          <li key={item.name}>
            <div className="flex flex-wrap items-baseline justify-between gap-2 text-sm">
              <span>{item.name}: <strong className="text-base tabular-nums">{item.value === null ? "Missing" : item.value.toLocaleString("en-US")}</strong></span>
              <DataLabelBadge label={item.label} />
            </div>
            <div aria-hidden="true" className="mt-1.5 h-4 rounded-[2px] bg-sunken">
              {item.value !== null && <div className="h-full rounded-[2px]" style={{
                width: `${(100 * item.value) / largest}%`,
                background: item.reference ? `color-mix(in srgb, ${labelColor(item.label)} 45%, var(--surface))` : labelColor(item.label),
              }} />}
            </div>
          </li>
        ))}
      </ul>
    </ChartFrame>
  );
}

export function PredictionScatterChart({ points, ...meta }: ChartMeta & { points: { actual: number; predicted: number }[] }) {
  const values = points.flatMap((point) => [point.actual, point.predicted]);
  const minimum = values.length ? Math.min(...values) : 0;
  const maximum = values.length ? Math.max(...values) : 1;
  return (
    <ChartFrame {...meta}>
      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart accessibilityLayer margin={{ top: 12, right: 12, left: -8, bottom: 12 }}>
            <CartesianGrid stroke="var(--line)" />
            <XAxis type="number" dataKey="actual" name="Actual" domain={[minimum, maximum]} {...axisStyle} tickFormatter={readable} label={{ value: "Actual", fill: "var(--muted)", position: "insideBottom", offset: -8 }} />
            <YAxis type="number" dataKey="predicted" name="Predicted" domain={[minimum, maximum]} {...axisStyle} tickFormatter={readable} />
            <Tooltip {...tooltipStyle} />
            <ReferenceLine segment={[{ x: minimum, y: minimum }, { x: maximum, y: maximum }]} stroke="var(--line-strong)" strokeDasharray="4 4" label={{ value: "y = x", fill: "var(--muted)" }} />
            <Scatter name="Predicted vs actual" data={points} fill={labelColor(meta.label)} stroke="var(--surface)" isAnimationActive={false} />
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}
