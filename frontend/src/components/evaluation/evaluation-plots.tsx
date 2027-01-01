"use client";

import { CartesianGrid, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { axisStyle, PredictionScatterChart, tooltipStyle } from "@/components/charts/shared-charts";
import { DataLabelBadge, labelColor, type DataLabel } from "@/components/status/data-label-badge";
import type { Diagnostic } from "./evaluation-data";

export function EvaluationPlots({ diagnostic, label }: { diagnostic: Diagnostic; label: DataLabel }) {
  const context = `${diagnostic.target} (${diagnostic.unit}), ${diagnostic.horizon_min ? `${diagnostic.horizon_min} min` : "no horizon"}, ${diagnostic.group ?? "overall"}`;
  const residuals = diagnostic.points.map((p) => ({ predicted: p.predicted, residual: p.predicted - p.actual }));
  return <div className="space-y-3">
    <p className="text-sm"><DataLabelBadge label={label} /> Saved diagnostic sample: {diagnostic.points.length} pairs. This sample does not replace the full scoring cohort.</p>
    <div className="grid gap-5 xl:grid-cols-2">
      <PredictionScatterChart title={`Predicted vs actual: ${context}`} unit={diagnostic.unit} label={label} points={diagnostic.points} />
      <section className="panel flex flex-col" aria-label={`Residuals: ${context}`}>
        <div className="panel-head"><h4 className="text-base font-bold">Residuals: {context}</h4><DataLabelBadge label={label} /></div>
        <div className="p-4 pr-5"><div className="h-72 w-full"><ResponsiveContainer width="100%" height="100%">
          <ScatterChart accessibilityLayer margin={{ top: 12, right: 12, left: -8, bottom: 12 }}><CartesianGrid stroke="var(--line)" />
            <XAxis type="number" dataKey="predicted" name="Predicted" {...axisStyle} label={{ value: `Predicted, ${diagnostic.unit}`, fill: "var(--muted)", position: "insideBottom", offset: -8 }} />
            <YAxis type="number" dataKey="residual" name="Residual" {...axisStyle} />
            <Tooltip {...tooltipStyle} /><ReferenceLine y={0} stroke="var(--line-strong)" strokeDasharray="4 4" />
            <Scatter data={residuals} name="Residual" fill={labelColor(label)} stroke="var(--surface)" isAnimationActive={false} />
          </ScatterChart>
        </ResponsiveContainer></div></div>
        <p className="px-5 pb-4 text-sm text-muted">Residual = predicted − actual; units: {diagnostic.unit}.</p>
      </section>
    </div>
  </div>;
}
