"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getSimulation } from "@/lib/api/client";
import type { SimulationResult as Run } from "@/lib/contracts/SimulationResult";
import { DataLabelBadge } from "@/components/status/data-label-badge";

export function metrics(r: Run): [string, string | number][] {
  const show = (x: number | null, unit: string) => (x === null ? "Unavailable" : x.toFixed(2) + " " + unit);
  return [
    ["Requested", r.requested],
    ["Loaded", r.loaded],
    ["Departed", r.departed],
    ["Arrived", r.arrived],
    ["Unfinished", r.unfinished],
    ["Via detour", r.trips_via_detour],
    ["Teleports", r.teleport_count],
    ["Completion", r.completion_rate === null ? "Unavailable" : (100 * r.completion_rate).toFixed(1) + "%"],
    ["Mean speed", show(r.mean_speed_kmh, "km/h")],
    ["Mean total delay", show(r.mean_total_delay_s, "s")],
    ["Mean journey", show(r.mean_journey_time_s, "s")],
  ];
}

export function comparable(a: Run, b: Run) {
  const x = a.scenario,
    y = b.scenario;
  return (
    a.run_status === "completed" &&
    b.run_status === "completed" &&
    x.closed_edges.length === 0 &&
    y.closed_edges.length === 1 &&
    x.network_id === y.network_id &&
    x.network_version === y.network_version &&
    x.seed === y.seed &&
    x.demand_vph !== undefined &&
    x.demand_vph === y.demand_vph &&
    x.sim_end_s === y.sim_end_s &&
    x.route_policy === y.route_policy &&
    a.sumo_version === b.sumo_version
  );
}

export function Comparison({ open, closed }: { open: string; closed: string }) {
  const [pair, setPair] = useState<[Run, Run] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const c = new AbortController();
    Promise.all([getSimulation(open, c.signal), getSimulation(closed, c.signal)])
      .then(([a, b]) => {
        if (c.signal.aborted) return;
        if (!comparable(a, b))
          setError(
            "Choose completed open and closed runs with matching network, demand, seed, routing and versions.",
          );
        else setPair([a, b]);
      })
      .catch(() => {
        if (!c.signal.aborted) setError("One or both simulation results are unavailable.");
      });
    return () => c.abort();
  }, [open, closed]);
  const a = pair?.[0],
    b = pair?.[1];
  const rows = b ? metrics(b) : [];
  return (
    <section className="max-w-4xl space-y-5">
      <Link href="/scenario" className="font-medium text-blue-700">
        ← Scenario Simulator
      </Link>
      <h1 className="text-3xl font-bold tracking-tight">Compare runs</h1>
      {error ? (
        <p role="alert">{error}</p>
      ) : a && b ? (
        <>
          <div className="flex flex-wrap items-center gap-3">
            <DataLabelBadge label="simulated" />
            {a.scenario.network_version} · {a.scenario.demand_vph} veh/h · Seed {a.scenario.seed} ·{" "}
            {a.sumo_version}
          </div>
          <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
            <table className="w-full text-right text-sm tabular-nums">
              <thead className="bg-slate-900 text-white">
                <tr>
                  <th className="p-4 text-left">Metric</th>
                  <th className="p-4">Open</th>
                  <th className="p-4">{b.scenario.closed_edges[0]} closed</th>
                </tr>
              </thead>
              <tbody>
                {metrics(a).map(([label, value], i) => (
                  <tr key={label} className="border-t border-slate-100 even:bg-slate-50">
                    <th className="p-3 text-left font-medium">{label}</th>
                    <td className="p-3">{value}</td>
                    <td className="p-3">{rows[i][1]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="break-all text-xs text-slate-600">
            Open · {a.run_id}
            <br />
            Closed · {b.run_id}
          </p>
        </>
      ) : (
        <p>Loading runs…</p>
      )}
    </section>
  );
}
