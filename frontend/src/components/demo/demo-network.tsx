"use client";

import { useState } from "react";

import { NetworkMap } from "@/components/map/network-map";
import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";

export function DemoNetwork({ network }: { network: NetworkSpec }) {
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null);
  return (
    <div className="space-y-2">
      <NetworkMap network={network} selectedEdgeId={selectedEdgeId} onSelectEdge={setSelectedEdgeId} />
      <p className="text-sm text-slate-600">Selected edge: {selectedEdgeId ?? "none"}</p>
    </div>
  );
}
