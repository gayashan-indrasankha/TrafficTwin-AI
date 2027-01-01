"use client";

import { useEffect, useState } from "react";
import { Play, ChartNoAxesCombined, SlidersHorizontal, Check, LoaderCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { JobStatusPoller } from "@/components/status/job-status-poller";
import { getSimulation, startSimulation, getNetworks, estimateScenario } from "@/lib/api/client";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import type { SimulationResult } from "@/lib/contracts/SimulationResult";

import { Road } from "./scenario/route";
import "./scenario/workspace.css";
import Link from "next/link";
import { NetworkMap } from "@/components/map/network-map";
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
  const [sending, setSending] = useState<"ml" | "sumo" | null>(null);
  const [id, setId] = useState("");
  const [terminal, setTerminal] = useState<JobStatus | null>(null);
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [normal, setNormal] = useState("");
  const [estimate, setEstimate] = useState<SurrogateResult | null>(null);
  const [error, setError] = useState("");
  const busy = !!sending || (!!id && !terminal) || (terminal?.state === "succeeded" && !result && !error);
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
    setSending(ml ? "ml" : "sumo");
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
      setSending(null);
    }
  }

  return (
    <div className="scenario-view max-w-6xl space-y-6">
      <header>
        <h1 className="text-3xl font-bold tracking-tight">Scenario Simulator</h1>
        <p className="mt-2 text-slate-600">
          Compare an open road with a closure using the same demand and seed.
        </p>
      </header>
      {!network && !error && <p role="status">Loading networks…</p>}
      {network && (
        <section className="grid items-stretch gap-5 md:grid-cols-[minmax(304px,2fr)_3fr] lg:grid-cols-[minmax(314px,2fr)_3fr]">
          <fieldset
            disabled={busy}
            className="min-w-0 space-y-4 rounded-xl border border-slate-200 bg-white p-5 text-sm font-medium"
          >
            <legend className="sr-only">Simulation settings</legend>
            <div className="flex items-center gap-2 border-b border-slate-100 pb-4 font-semibold">
              <SlidersHorizontal size={16} className="text-teal-700" />
              Simulation settings
              <span className="ml-auto">
                <DataLabelBadge label="synthetic" />
              </span>
            </div>
            <label className="block">
              Network
              <select
                className={field}
                aria-label="Network"
                value={index}
                onChange={(e) => {
                  reset();
                  setIndex(Number(e.target.value));
                  setEdge("");
                  setDemand(networks[Number(e.target.value)].kind === "osm" ? "300" : "600");
                }}
              >
                {networks.map((n, i) => (
                  <option key={n.network_id} value={i}>
                    {n.kind === "osm" ? "SR-87 northbound · San Jose" : "Six-node benchmark"}
                  </option>
                ))}
              </select>
            </label>
            {osm && (
              <p className="text-sm text-slate-700">
                SR-87 demand is synthetic and has not been calibrated against observed traffic.
              </p>
            )}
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
              {low}–{high} veh/h · 15 min demand · {osm ? 60 : 30} min run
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
              <label className="flex cursor-pointer items-center justify-between gap-2 border-y border-slate-100 py-3">
                Close road A–B
                <input
                  type="checkbox"
                  aria-label="Close road A–B"
                  className="h-6 w-11 shrink-0 cursor-pointer appearance-none rounded-full bg-slate-300 p-1 before:block before:size-4 before:rounded-full before:bg-white before:shadow-sm checked:bg-teal-700 checked:before:translate-x-5"
                  checked={!!edge}
                  onChange={(e) => selectEdge(e.target.checked ? "AB" : "")}
                />
              </label>
            )}
            <div className="flex flex-wrap gap-2">
              <Button className="primary grow px-2" disabled={!valid || busy} onClick={() => run()}>
                {busy && sending !== "ml" ? <LoaderCircle className="animate-spin" /> : <Play />}Run
                simulation
              </Button>
              {!osm && (
                <Button
                  className="grow px-2"
                  variant="outline"
                  disabled={!valid || busy}
                  onClick={() => run(true)}
                >
                  {sending === "ml" ? <LoaderCircle className="animate-spin" /> : <ChartNoAxesCombined />}
                  ML estimate
                </Button>
              )}
            </div>
            {normal && (
              <p className="flex items-center gap-2 text-teal-800">
                <Check size={16} />
                Open run saved for comparison.
              </p>
            )}
          </fieldset>
          <div className="min-w-0">
            {osm ? (
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <NetworkMap network={network} selectedEdgeId={edge || null} onSelectEdge={selectEdge} />
              </div>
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
          <section className="rounded-xl border border-amber-200 bg-white p-5">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="font-semibold">Benchmark prediction</h2>
              <DataLabelBadge label="ml_estimate" />
              <span className="text-sm text-teal-800">Within supported range</span>
            </div>
            <p className="my-2 text-sm">
              The model ignores the random seed. The simple piecewise interpolation baseline was more
              accurate on both v1 validation and test data. On average in the v1 test, the model
              overestimated the increase in journey time from closing A–B by about 17 seconds.{" "}
              <a
                className="font-medium text-teal-800 underline underline-offset-2"
                href="https://github.com/gayashan-indrasankha/TrafficTwin-AI/blob/main/docs/research/RQ1_MODEL_CARD.md"
              >
                RQ1 model card
              </a>
            </p>
            <dl className="my-4 grid gap-4 border-y border-slate-100 py-4 sm:grid-cols-3">
              {Object.entries(estimate.predictions).map(([k, v]) => (
                <div key={k}>
                  <dt className="text-sm text-slate-600">
                    {k
                      .replace(/_(kmh|s)$/, "")
                      .replaceAll("_", " ")
                      .replace(/^m/, "M")}
                  </dt>
                  <dd className="text-xl font-semibold">
                    {v.toFixed(2)} {estimate.units[k]}
                  </dd>
                </div>
              ))}
            </dl>
            <p className="text-xs text-slate-600">
              {estimate.model_id} · {estimate.model_version}
            </p>
          </section>
        )}
        {result && (
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="font-semibold">Simulation result</h2>
              <DataLabelBadge label={result.label} />
              <span>Run {result.run_status}</span>
              {normal && edge && result.run_status === "completed" && (
                <Button className="primary sm:ml-auto" asChild>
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
            <dl className="mt-4 grid grid-cols-2 gap-y-4 border-t border-slate-100 pt-4 sm:grid-cols-3 xl:grid-cols-4">
              {metrics(result).map(([label, value]) => (
                <div key={label}>
                  <dt className="text-sm text-slate-600">{label}</dt>
                  <dd className="text-base font-semibold tabular-nums sm:text-xl">{value}</dd>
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
