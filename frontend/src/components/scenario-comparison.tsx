"use client";

import { useEffect, useState } from "react";
import "./scenario/workspace.css";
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

function Impact({
  title,
  open,
  closed,
  unit,
}: {
  title: string;
  open: number | null;
  closed: number | null;
  unit: string;
}) {
  const limit = Math.max(open ?? 0, closed ?? 0, 0.01);
  const delta = open === null || closed === null ? null : closed - open;
  return (
    <div className="min-w-0 space-y-3">
      <div className="flex flex-wrap items-baseline justify-between gap-1">
        <h2 className="text-sm font-semibold">{title}</h2>
        {delta !== null && (
          <span className="text-sm text-slate-600">
            {delta > 0 ? "+" : ""}
            {delta.toFixed(2)} {unit}
          </span>
        )}
      </div>
      {[open, closed].map((v, i) => (
        <div key={i} className="flex items-center gap-3 text-xs">
          <span className="w-11 text-slate-600">{i ? "Closed" : "Open"}</span>
          <span className="h-2 flex-1 overflow-hidden rounded-sm bg-slate-100">
            {v !== null && (
              <span
                className={"block h-full rounded-sm " + (i ? "bg-[#c47440]" : "bg-[#087b78]")}
                style={{ width: (100 * v) / limit + "%" }}
              />
            )}
          </span>
          <span className="w-20 text-right font-medium">
            {v === null ? "Unavailable" : v.toFixed(2) + " " + unit}
          </span>
        </div>
      ))}
    </div>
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
    <section className="scenario-view max-w-6xl space-y-5">
      <Link href="/scenario" className="inline-block text-sm font-medium text-teal-800">
        ← Scenario Simulator
      </Link>
      <h1 className="text-3xl font-bold tracking-tight">Compare runs</h1>
      {error ? (
        <p role="alert">{error}</p>
      ) : a && b ? (
        <>
          <div className="flex flex-wrap items-center gap-2 text-sm text-slate-600">
            <DataLabelBadge label="simulated" />
            {a.scenario.network_version} · {a.scenario.demand_vph} veh/h · Seed {a.scenario.seed} ·{" "}
            {a.sumo_version}
          </div>
          {a.scenario.network_id === "sr87-n" && (
            <p className="text-sm text-slate-700">
              SR-87 demand is synthetic and has not been calibrated against observed traffic.
            </p>
          )}
          <div className="grid gap-6 rounded-xl border border-slate-200 bg-white p-5 xl:grid-cols-3">
            <Impact
              title="Mean journey"
              open={a.mean_journey_time_s}
              closed={b.mean_journey_time_s}
              unit="s"
            />
            <Impact
              title="Mean total delay"
              open={a.mean_total_delay_s}
              closed={b.mean_total_delay_s}
              unit="s"
            />
            <Impact title="Mean speed" open={a.mean_speed_kmh} closed={b.mean_speed_kmh} unit="km/h" />
          </div>
          <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
            <table className="w-full text-right text-xs sm:text-sm tabular-nums">
              <thead className="bg-slate-100 text-slate-700">
                <tr>
                  <th className="p-2 sm:p-4 text-left">Metric</th>
                  <th className="p-2 sm:p-4 text-teal-800">Open</th>
                  <th className="p-2 sm:p-4 text-amber-900 [overflow-wrap:anywhere]">
                    {b.scenario.closed_edges[0]} closed
                  </th>
                </tr>
              </thead>
              <tbody>
                {metrics(a).map(([label, value], i) => (
                  <tr key={label} className="border-t border-slate-100 hover:bg-slate-50">
                    <th className="p-2 sm:p-3 text-left font-medium">{label}</th>
                    <td className="whitespace-nowrap p-2 sm:p-3">{value}</td>
                    <td className="whitespace-nowrap p-2 sm:p-3">{rows[i][1]}</td>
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
