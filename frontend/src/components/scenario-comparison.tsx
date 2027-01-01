"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { getSimulation } from "@/lib/api/client";
import type { SimulationResult as Run } from "@/lib/contracts/SimulationResult";
import { PageHeader } from "@/components/shell/page-header";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { Road } from "./scenario/route";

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
  const change = delta !== null && open ? (100 * delta) / open : null;
  const sign = (value: number) => (value > 0 ? "+" : value < 0 ? "−" : "");
  return (
    <section aria-label={title} className="panel p-5">
      <h2 className="font-bold">{title}</h2>
      <p className="mt-1 text-[2rem] font-extrabold leading-tight tracking-[-0.01em] tabular-nums">
        {delta === null ? "Unavailable" : <>{sign(delta)}{Math.abs(delta).toFixed(2)} <span className="text-base font-bold text-muted">{unit}</span></>}
      </p>
      <p className="text-sm text-muted">{change === null ? "No percentage" : `${sign(change)}${Math.abs(change).toFixed(1)}%`} with the road closed</p>
      <div className="mt-5 space-y-3">
        {[open, closed].map((v, i) => (
          <div key={i}>
            <p className="flex justify-between text-sm"><span>{i ? "Closed" : "Open"}</span><span className="font-bold tabular-nums">{v === null ? "Unavailable" : v.toFixed(2) + " " + unit}</span></p>
            <div aria-hidden="true" className="mt-1 h-4 rounded-[2px] bg-sunken">
              {v !== null && <div className={"h-full rounded-[2px] " + (i ? "bg-closed" : "bg-brand")} style={{ width: (100 * v) / limit + "%" }} />}
            </div>
          </div>
        ))}
      </div>
    </section>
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
  const sixNode = b?.scenario.closed_edges[0] === "AB";
  return (
    <div className="space-y-5">
      <Link href="/scenario" className="inline-flex items-center gap-1.5 text-sm font-semibold text-link hover:underline">
        <ArrowLeft aria-hidden="true" className="size-4" />Scenario Simulator
      </Link>
      <PageHeader title="Compare runs" place={a ? (a.scenario.network_id === "sr87-n" ? "bay-area" : "six-node") : undefined}>
        {a && b ? (
          <span className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
            <DataLabelBadge label="simulated" />
            <span>{a.scenario.network_version} · {a.scenario.demand_vph} veh/h · Seed {a.scenario.seed} · {a.sumo_version}</span>
          </span>
        ) : null}
      </PageHeader>
      {error ? (
        <ErrorState message={error} />
      ) : a && b ? (
        <>
          {a.scenario.network_id === "sr87-n" && (
            <p className="text-sm text-muted">
              SR-87 demand is synthetic and has not been calibrated against observed traffic.
            </p>
          )}
          <div className="grid gap-5 lg:grid-cols-3">
            <Impact title="Mean journey" open={a.mean_journey_time_s} closed={b.mean_journey_time_s} unit="s" />
            <Impact title="Mean total delay" open={a.mean_total_delay_s} closed={b.mean_total_delay_s} unit="s" />
            <Impact title="Mean speed" open={a.mean_speed_kmh} closed={b.mean_speed_kmh} unit="km/h" />
          </div>
          <div className={sixNode ? "grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_26rem]" : ""}>
            <div className="panel overflow-x-auto">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">Metric</th>
                    <th scope="col" className="num">Open</th>
                    <th scope="col" className="num">{b.scenario.closed_edges[0]} closed</th>
                  </tr>
                </thead>
                <tbody>
                  {metrics(a).map(([label, value], i) => (
                    <tr key={label}>
                      <th scope="row">{label}</th>
                      <td className="num">{value}</td>
                      <td className="num">{rows[i][1]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {sixNode ? (
              <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-1">
                <div className="flex flex-col"><p className="mb-1.5 text-sm font-bold">Open road</p><div className="flex-1"><Road closed={false} compact /></div></div>
                <div className="flex flex-col"><p className="mb-1.5 text-sm font-bold">A–B closed</p><div className="flex-1"><Road closed compact /></div></div>
              </div>
            ) : null}
          </div>
          <p className="break-all text-[0.8125rem] text-muted">
            Open run: {a.run_id}
            <br />
            Closed run: {b.run_id}
          </p>
        </>
      ) : (
        <LoadingState message="Loading runs…" />
      )}
    </div>
  );
}
