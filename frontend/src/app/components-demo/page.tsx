import type { Metadata } from "next";

import fixture from "../../../../data/fixtures/tt016_demo.json";
import { ComparisonBarChart, PredictionScatterChart, TimeSeriesChart } from "@/components/charts/shared-charts";
import { DemoNetwork } from "@/components/demo/demo-network";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";

export const metadata: Metadata = { title: "Shared components demo" };

export default function ComponentsDemo() {
  return (
    <div className="space-y-8">
      <header className="space-y-3">
        <div className="flex items-center gap-3">
          <h1 className="text-3xl font-bold text-slate-950">Shared components demo</h1>
          <DataLabelBadge label="synthetic" />
        </div>
        <p className="text-slate-600">Illustrative fixture only. These values are not measured traffic or model results.</p>
      </header>
      <DemoNetwork network={fixture.network as NetworkSpec} />
      <div className="grid gap-5 lg:grid-cols-2">
        <TimeSeriesChart title="Speed history and forecast" unit="km/h" label="synthetic" history={fixture.history} forecast={fixture.forecast} />
        <ComparisonBarChart title="Scenario comparison" unit="km/h" items={fixture.comparison as { name: string; value: number | null; label: "synthetic" }[]} />
        <PredictionScatterChart title="Predicted vs actual" unit="km/h" label="synthetic" points={fixture.scatter} />
      </div>
    </div>
  );
}
