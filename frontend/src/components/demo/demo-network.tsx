"use client";

import { useState } from "react";

import { NetworkMap } from "@/components/map/network-map";
import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";

export function DemoNetwork({ network }: { network: NetworkSpec }) {
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null);
  return (
    <div className="panel space-y-2 p-5">
      <NetworkMap network={network} selectedEdgeId={selectedEdgeId} onSelectEdge={setSelectedEdgeId} />
      <p className="text-sm text-muted">Selected edge: {selectedEdgeId ?? "none"}</p>
    </div>
  );
}
