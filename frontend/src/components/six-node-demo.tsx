"use client";

import { useEffect, useState } from "react";
import { Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { JobStatusPoller } from "@/components/status/job-status-poller";
import { getSimulation, startSimulation } from "@/lib/api/client";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import type { SimulationResult } from "@/lib/contracts/SimulationResult";

function Road({ closed }: { closed: boolean }) {
  return (
    <svg
      viewBox="0 0 440 164"
      role="img"
      aria-label={closed ? "A to B closed. Detour via C and D." : "Direct route via A and B open."}
      className="w-full rounded-xl bg-slate-50"
    >
      <path d="M110 48V126H330V48" fill="none" stroke={closed ? "#2563eb" : "#cbd5e1"} strokeWidth="7" />
      <path d="M32 48H110M330 48H408" stroke="#2563eb" strokeWidth="7" />
      <path
        d="M110 48H330"
        stroke={closed ? "#be123c" : "#2563eb"}
        strokeDasharray={closed ? "8 6" : undefined}
        strokeWidth="7"
      />
      <text x="220" y="26" textAnchor="middle" fontSize="13" fill={closed ? "#9f1239" : "#1e40af"}>
        {closed ? "Closed" : "Open"}
      </text>
      {[
        [32, 48],
        [110, 48],
        [330, 48],
        [408, 48],
        [110, 126],
        [330, 126],
      ].map(([x, y], i) => (
        <g key={i}>
          <circle cx={x} cy={y} r="16" fill="white" stroke="#334155" strokeWidth="2" />
          <text x={x} y={y + 5} fontSize="14" fontWeight="600" textAnchor="middle">
            {"SABTCD"[i]}
          </text>
        </g>
      ))}
    </svg>
  );
}

import Link from "next/link";
import { NetworkMap } from "@/components/map/network-map";
import { getNetworks, estimateScenario } from "@/lib/api/client";
import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";
import type { SurrogateResult } from "@/lib/contracts/SurrogateResult";
import type { ScenarioSpec } from "@/lib/contracts/SimulationResult";
import { metrics } from "./scenario-comparison";

const field =
  "mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base text-slate-950";

export function SixNodeDemo() {
  const [networks, setNetworks] = useState<NetworkSpec[]>([]);
  const [index, setIndex] = useState(0);
  const [edge, setEdge] = useState("");
  const [demand, setDemand] = useState("600");
  const [seed, setSeed] = useState("42");
  const [sending, setSending] = useState(false);
  const [id, setId] = useState("");
  const [terminal, setTerminal] = useState<JobStatus | null>(null);
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [normal, setNormal] = useState("");
  const [estimate, setEstimate] = useState<SurrogateResult | null>(null);
  const [error, setError] = useState("");
  const busy = sending || (!!id && !terminal) || (terminal?.state === "succeeded" && !result && !error);
  const network = networks[index];
  const osm = network?.kind === "osm";
  const low = osm ? 100 : 300,
    high = osm ? 1200 : 1400;
  const valid =
    Number(demand) >= low &&
    Number(demand) <= high &&
    Number.isInteger(Number(demand)) &&
    seed !== "" &&
    Number.isInteger(Number(seed)) &&
    Number(seed) >= 0 &&
    Number(seed) <= 2147483647;

  useEffect(() => {
    const controller = new AbortController();
    getNetworks(controller.signal)
      .then(setNetworks)
      .catch(() => {
        if (!controller.signal.aborted) setError("Cannot load networks. Check the API and refresh.");
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (terminal?.state !== "succeeded") return;
    const controller = new AbortController();
    const signal = controller.signal;
    getSimulation(terminal.result_ref ?? "", signal)
      .then((data) => {
        if (signal.aborted) return;
        setResult(data);
        if (!data.scenario.closed_edges.length && data.run_status === "completed") setNormal(data.run_id);
      })
      .catch(() => {
        if (!signal.aborted) setError("Could not retrieve the simulation result.");
      });
    return () => controller.abort();
  }, [terminal]);

  function reset(keepNormal = false) {
    if (!keepNormal) setNormal("");
    setResult(null);
    setTerminal(null);
    setId("");
    setError("");
    setEstimate(null);
  }
  function selectEdge(value: string) {
    if (busy) return;
    reset(true);
    setEdge(value);
  }
  async function run(ml = false) {
    const scenario: ScenarioSpec = {
      schema_version: "1.0",
      label: "synthetic",
      network_id: network.network_id,
      network_version: network.version,
      closed_edges: edge ? [edge] : [],
      seed: Number(seed),
      sim_end_s: osm ? 3600 : 1800,
      route_policy: osm ? "fastest" : "shortest",
      demand_vph: Number(demand),
    };
    setSending(true);
    setError("");
    try {
      if (ml) setEstimate(await estimateScenario(scenario));
      else {
        reset(!!edge);
        setId((await startSimulation(scenario)).job_id);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed.");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="max-w-6xl space-y-6">
      <header>
        <h1 className="text-3xl font-bold tracking-tight">Scenario Simulator</h1>
        <p className="mt-2 text-slate-600">
          Run an open road first, then close a link with the same demand and seed to compare.
        </p>
      </header>
      {network && (
        <section className="grid gap-6 rounded-2xl border border-slate-200 bg-white p-5 lg:grid-cols-[minmax(300px,2fr)_3fr]">
          <fieldset disabled={busy} className="space-y-4 text-sm font-medium">
            <label className="block">
              Network
              <select
                className={field}
                value={index}
                onChange={(e) => {
                  reset();
                  setIndex(Number(e.target.value));
                  setEdge("");
                  setDemand(Number(e.target.value) ? "300" : "600");
                }}
              >
                {networks.map((n, i) => (
                  <option key={n.network_id} value={i}>
                    {n.kind === "osm" ? "SR-87 northbound · San Jose" : "Six-node benchmark"}
                  </option>
                ))}
              </select>
            </label>
            <div className="grid grid-cols-2 gap-3">
              <label>
                Demand (veh/h)
                <input
                  className={field}
                  type="number"
                  min={low}
                  max={high}
                  value={demand}
                  onChange={(e) => {
                    reset();
                    setDemand(e.target.value);
                  }}
                />
              </label>
              <label>
                Seed
                <input
                  className={field}
                  type="number"
                  min={0}
                  max={2147483647}
                  value={seed}
                  onChange={(e) => {
                    reset();
                    setSeed(e.target.value);
                  }}
                />
              </label>
            </div>
            <p className="text-xs text-slate-600">
              <DataLabelBadge label="synthetic" /> {low}–{high} veh/h · 15 min demand · {osm ? 60 : 30} min
              run
            </p>
            {!valid && <p role="alert">Use whole numbers within range and a seed from 0 to 2147483647.</p>}
            {osm ? (
              <label className="block">
                Road closure
                <select className={field} value={edge} onChange={(e) => selectEdge(e.target.value)}>
                  <option value="">All roads open</option>
                  {network.eligible_closures.map((e) => (
                    <option key={e} value={e}>
                      {e}
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={!!edge}
                  onChange={(e) => selectEdge(e.target.checked ? "AB" : "")}
                />
                Close road A–B
              </label>
            )}
            <div className="flex flex-wrap gap-2">
              <Button disabled={!valid || busy} onClick={() => run()}>
                <Play />
                Run simulation
              </Button>
              {!osm && (
                <Button variant="outline" disabled={!valid || busy} onClick={() => run(true)}>
                  ML estimate
                </Button>
              )}
            </div>
            {normal && <p className="text-emerald-800">Open run saved for comparison.</p>}
          </fieldset>
          <div className="self-center min-w-0">
            {osm ? (
              <NetworkMap network={network} selectedEdgeId={edge || null} onSelectEdge={selectEdge} />
            ) : (
              <Road closed={!!edge} />
            )}
          </div>
        </section>
      )}
      <div aria-live="polite" className="space-y-4">
        {id && <JobStatusPoller key={id} jobId={id} onTerminal={setTerminal} />}
        {error && (
          <p role="alert" className="text-rose-800">
            {error}
          </p>
        )}
        {estimate && (
          <section className="rounded-xl border border-amber-200 bg-amber-50 p-5">
            <DataLabelBadge label="ml_estimate" /> {estimate.model_id} · {estimate.model_version} · Supported
            domain
            <p className="my-2 text-sm">
              Seed-independent estimate. The piecewise baseline performed better on v1 validation.
            </p>
            {Object.entries(estimate.predictions).map(([k, v]) => (
              <span className="mr-6 inline-block" key={k}>
                {k.replace(/_(kmh|s)$/, "").replaceAll("_", " ")}{" "}
                <b>
                  {v.toFixed(2)} {estimate.units[k]}
                </b>
              </span>
            ))}
          </section>
        )}
        {result && (
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="font-semibold">Simulation result</h2>
              <DataLabelBadge label={result.label} />
              <span>Run {result.run_status}</span>
              {normal && edge && result.run_status === "completed" && (
                <Button asChild>
                  <Link
                    href={
                      "/scenario/compare?open=" +
                      encodeURIComponent(normal) +
                      "&closed=" +
                      encodeURIComponent(result.run_id)
                    }
                  >
                    Compare runs
                  </Link>
                </Button>
              )}
            </div>
            {result.run_status !== "completed" && (
              <p>Incomplete trip data. Comparison requires completed runs.</p>
            )}
            <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
              {metrics(result).map(([label, value]) => (
                <div key={label}>
                  <dt className="text-sm text-slate-600">{label}</dt>
                  <dd className="text-xl font-semibold tabular-nums">{value}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-4 break-words text-xs text-slate-500">
              {result.run_id} · {result.sumo_version}
            </p>
          </section>
        )}
      </div>
    </div>
  );
}
