"use client";

import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, ReferenceLine,
  ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";

import { DataLabelBadge, type DataLabel } from "@/components/status/data-label-badge";
import { timeSeriesRows, type ForecastPoint, type HistoryPoint } from "./chart-data";

type ChartMeta = { title: string; unit: string; label: DataLabel };

function ChartFrame({ title, unit, label, children, footer }: Omit<ChartMeta, "label"> & {
  label?: DataLabel;
  children: React.ReactNode;
  footer?: React.ReactNode;
}) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4" aria-label={title}>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <h2 className="font-semibold text-slate-900">{title}</h2>
        {label && <DataLabelBadge label={label} />}
        <span className="text-sm text-slate-500">Unit: {unit}</span>
      </div>
      <div className="h-72 w-full">{children}</div>
      {footer}
    </section>
  );
}

const utcTime = (minute: number) => new Date(minute * 60_000).toISOString().slice(11, 16);

export function TimeSeriesChart({ history, forecast, ...meta }: ChartMeta & {
  history: HistoryPoint[];
  forecast?: ForecastPoint[];
}) {
  const rows = timeSeriesRows(history, forecast ?? []);
  return (
    <ChartFrame {...meta}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} accessibilityLayer>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis type="number" dataKey="minute_utc" domain={["dataMin", "dataMax"]} tickFormatter={utcTime} />
          <YAxis unit={` ${meta.unit}`} />
          <Tooltip labelFormatter={(value) => `${utcTime(Number(value))} UTC`} />
          {forecast && <Legend />}
          <Line name="History" dataKey="history" stroke="#1d4ed8" strokeWidth={2} dot={{ r: 4 }} connectNulls={false} isAnimationActive={false} />
          {forecast && <Line name="Forecast" dataKey="forecast" stroke="#ea580c" strokeWidth={2} strokeDasharray="6 4" dot={{ r: 4 }} isAnimationActive={false} />}
        </LineChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}

export type ComparisonItem = { name: string; value: number | null; label: DataLabel };

const barColors: Record<DataLabel, string> = {
  observed: "#047857",
  simulated: "#7c3aed",
  ml_estimate: "#b45309",
  forecast_replay: "#0369a1",
  synthetic: "#475569",
};

export function ComparisonBarChart({ items, ...meta }: Omit<ChartMeta, "label"> & { items: ComparisonItem[] }) {
  return (
    <ChartFrame {...meta} footer={
      <ul className="mt-3 flex flex-wrap gap-3 text-sm" aria-label="Bar values and data labels">
        {items.map((item) => (
          <li key={item.name} className="flex items-center gap-2">
            <span>{item.name}: {item.value === null ? "Missing" : `${item.value} ${meta.unit}`}</span>
            <DataLabelBadge label={item.label} />
          </li>
        ))}
      </ul>
    }>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={items} accessibilityLayer>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="name" />
          <YAxis unit={` ${meta.unit}`} />
          <Tooltip />
          <Bar dataKey="value" name={meta.unit} isAnimationActive={false}>
            {items.map((item) => <Cell key={item.name} fill={barColors[item.label]} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}

export function PredictionScatterChart({ points, ...meta }: ChartMeta & {
  points: { actual: number; predicted: number }[];
}) {
  const values = points.flatMap((point) => [point.actual, point.predicted]);
  const minimum = values.length ? Math.min(...values) : 0;
  const maximum = values.length ? Math.max(...values) : 1;
  return (
    <ChartFrame {...meta}>
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart accessibilityLayer>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis type="number" dataKey="actual" name="Actual" unit={` ${meta.unit}`} domain={[minimum, maximum]} />
          <YAxis type="number" dataKey="predicted" name="Predicted" unit={` ${meta.unit}`} domain={[minimum, maximum]} />
          <Tooltip cursor={{ strokeDasharray: "3 3" }} />
          <ReferenceLine segment={[{ x: minimum, y: minimum }, { x: maximum, y: maximum }]} stroke="#64748b" strokeDasharray="4 4" label="y = x" />
          <Scatter name="Predicted vs actual" data={points} fill="#0891b2" isAnimationActive={false} />
        </ScatterChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
