import type { Metadata } from "next";

import fixture from "../../../../data/fixtures/tt016_demo.json";
import { ComparisonBarChart, PredictionScatterChart, TimeSeriesChart } from "@/components/charts/shared-charts";
import { DemoNetwork } from "@/components/demo/demo-network";
import { PageHeader } from "@/components/shell/page-header";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";

export const metadata: Metadata = { title: "Shared components demo" };

export default function ComponentsDemo() {
  return (
    <div className="space-y-5">
      <PageHeader title="Shared components demo" actions={<DataLabelBadge label="synthetic" />}>
        Illustrative fixture only. These values are not measured traffic or model results.
      </PageHeader>
      <DemoNetwork network={fixture.network as NetworkSpec} />
      <div className="grid gap-5 lg:grid-cols-2">
        <TimeSeriesChart title="Speed history and forecast" unit="km/h" label="synthetic" history={fixture.history} forecast={fixture.forecast} />
        <ComparisonBarChart title="Scenario comparison" unit="km/h" items={fixture.comparison as { name: string; value: number | null; label: "synthetic" }[]} />
        <PredictionScatterChart title="Predicted vs actual" unit="km/h" label="synthetic" points={fixture.scatter} />
      </div>
    </div>
  );
}
