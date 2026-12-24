"use client";

import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";

import { DataLabelBadge, type DataLabel } from "@/components/status/data-label-badge";
import { timeSeriesRows, type ForecastPoint, type HistoryPoint } from "./chart-data";

type ChartMeta = { title: string; unit: string; label: DataLabel };

function ChartFrame({ title, unit, label, children }: ChartMeta & { children: React.ReactNode }) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4" aria-label={title}>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <h2 className="font-semibold text-slate-900">{title}</h2>
        <DataLabelBadge label={label} />
        <span className="text-sm text-slate-500">Unit: {unit}</span>
      </div>
      <div className="h-72 w-full">{children}</div>
    </section>
  );
}

const utcTime = (value: string) => value.slice(11, 16);

export function TimeSeriesChart({ history, forecast, ...meta }: ChartMeta & {
  history: HistoryPoint[];
  forecast: ForecastPoint[];
}) {
  const rows = timeSeriesRows(history, forecast);
  return (
    <ChartFrame {...meta}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} accessibilityLayer>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="timestamp_utc" tickFormatter={utcTime} />
          <YAxis unit={` ${meta.unit}`} />
          <Tooltip labelFormatter={(value) => `${value} UTC`} />
          <Legend />
          <Line name="History" dataKey="history" stroke="#1d4ed8" strokeWidth={2} dot={false} connectNulls={false} isAnimationActive={false} />
          <Line name="Forecast" dataKey="forecast" stroke="#ea580c" strokeWidth={2} strokeDasharray="6 4" dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}

export function ComparisonBarChart({ items, ...meta }: ChartMeta & { items: { name: string; value: number }[] }) {
  return (
    <ChartFrame {...meta}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={items} accessibilityLayer>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="name" />
          <YAxis unit={` ${meta.unit}`} />
          <Tooltip />
          <Bar dataKey="value" name={meta.unit} fill="#2563eb" isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}

export function PredictionScatterChart({ points, ...meta }: ChartMeta & {
  points: { actual: number; predicted: number }[];
}) {
  return (
    <ChartFrame {...meta}>
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart accessibilityLayer>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis type="number" dataKey="actual" name="Actual" unit={` ${meta.unit}`} />
          <YAxis type="number" dataKey="predicted" name="Predicted" unit={` ${meta.unit}`} />
          <Tooltip cursor={{ strokeDasharray: "3 3" }} />
          <Scatter name="Predicted vs actual" data={points} fill="#0891b2" isAnimationActive={false} />
        </ScatterChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
