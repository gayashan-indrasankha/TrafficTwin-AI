"use client";

import { CartesianGrid, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { PredictionScatterChart } from "@/components/charts/shared-charts";
import { DataLabelBadge, type DataLabel } from "@/components/status/data-label-badge";
import type { Diagnostic } from "./evaluation-data";

export function EvaluationPlots({ diagnostic, label }: { diagnostic: Diagnostic; label: DataLabel }) {
  const context = `${diagnostic.target} (${diagnostic.unit}), ${diagnostic.horizon_min ? `${diagnostic.horizon_min} min` : "no horizon"}, ${diagnostic.group ?? "overall"}`;
  const residuals = diagnostic.points.map((p) => ({ predicted: p.predicted, residual: p.predicted - p.actual }));
  return <div className="space-y-3">
    <p><DataLabelBadge label={label} /> Saved diagnostic sample: {diagnostic.points.length} pairs. This sample does not replace the full scoring cohort.</p>
    <PredictionScatterChart title={`Predicted vs actual: ${context}`} unit={diagnostic.unit} label={label} points={diagnostic.points} />
    <section className="rounded-xl border bg-white p-4" aria-label={`Residuals: ${context}`}>
      <h4 className="font-semibold">Residuals: {context}</h4>
      <p><DataLabelBadge label={label} /> Residual = predicted − actual; units: {diagnostic.unit}.</p>
      <div className="h-72 w-full"><ResponsiveContainer width="100%" height="100%">
        <ScatterChart accessibilityLayer><CartesianGrid strokeDasharray="3 3" />
          <XAxis type="number" dataKey="predicted" name="Predicted" unit={` ${diagnostic.unit}`} />
          <YAxis type="number" dataKey="residual" name="Residual" unit={` ${diagnostic.unit}`} />
          <Tooltip /><ReferenceLine y={0} stroke="#64748b" strokeDasharray="4 4" />
          <Scatter data={residuals} name="Residual" fill="#0891b2" isAnimationActive={false} />
        </ScatterChart>
      </ResponsiveContainer></div>
    </section>
  </div>;
}
