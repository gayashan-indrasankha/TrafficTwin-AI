"use client";

import { useEffect, useState } from "react";
import { ChartNoAxesCombined, Check, LoaderCircle, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/shell/page-header";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { JobStatusPoller } from "@/components/status/job-status-poller";
import { getSimulation, startSimulation, getNetworks, estimateScenario } from "@/lib/api/client";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import type { SimulationResult } from "@/lib/contracts/SimulationResult";

import { Road } from "./scenario/route";
import Link from "next/link";
import { NetworkMap } from "@/components/map/network-map";
import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";
import type { SurrogateResult } from "@/lib/contracts/SurrogateResult";
import type { ScenarioSpec } from "@/lib/contracts/SimulationResult";
import { metrics } from "./scenario-comparison";
import { Panel, Stat } from "@/components/ui/panel";
import { cn } from "@/lib/utils";

/** What the user has done and what comes next. The comparison needs one open and one closed run. */
function Steps({ open, closed }: { open: boolean; closed: boolean }) {
  const steps = [
    { text: open ? "Open run saved for comparison." : "Run with all roads open", done: open },
    { text: "Close a road and run again", done: closed },
    { text: "Compare the two runs", done: false },
  ];
  const current = steps.findIndex((step) => !step.done);
  return (
    <ol className="grid overflow-hidden rounded-panel border border-line bg-surface sm:grid-cols-3">
      {steps.map((step, index) => (
        <li key={index} aria-current={index === current ? "step" : undefined}
          className={cn("flex items-center gap-3 border-line px-5 py-3 not-first:border-t sm:not-first:border-l sm:not-first:border-t-0", index === current ? "font-bold" : "text-muted")}>
          <span className={cn("flex size-6 shrink-0 items-center justify-center rounded-full text-sm font-bold",
            step.done ? "bg-brand text-white" : index === current ? "bg-[#ffd24d] text-[#15211e]" : "border border-line-strong")}>
            {step.done ? <Check aria-label="Done" className="size-3.5" strokeWidth={3} /> : index + 1}
          </span>
          {step.text}
        </li>
      ))}
    </ol>
  );
}

const mainMetrics = ["Mean speed", "Mean total delay", "Mean journey", "Completion"];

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

  const closedDone = !!normal && !!result?.scenario.closed_edges.length && result.run_status === "completed";

  return (
    <div className="space-y-5">
      <PageHeader title="Scenario Simulator" place={network ? (osm ? "bay-area" : "six-node") : undefined}>
        Close a road and see what happens to the traffic. Both runs use the same demand and the same seed.
      </PageHeader>
      {!network && !error && <LoadingState message="Loading networks…" />}
      {network && (
        <>
        <Steps open={!!normal} closed={closedDone} />
        <section className="grid items-stretch gap-5 md:grid-cols-[19rem_minmax(0,1fr)] xl:grid-cols-[21rem_minmax(0,1fr)]">
          <fieldset disabled={busy} className="panel flex flex-col">
            <legend className="sr-only">Simulation settings</legend>
            <div className="panel-head"><h2 className="text-base font-bold">Settings</h2><DataLabelBadge label="synthetic" /></div>
            <div className="flex flex-1 flex-col gap-5 p-5">
              <label className="block text-sm font-semibold">
                Network
                <select
                  className="control mt-1.5 font-normal"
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
                <p className="text-sm text-muted">
                  SR-87 demand is synthetic and has not been calibrated against observed traffic.
                </p>
              )}
              <div>
                <div className="flex items-end justify-between gap-3">
                  <label htmlFor="demand" className="pb-2.5 text-sm font-semibold">Demand (veh/h)</label>
                  <input id="demand" className="control !w-24 text-right font-bold tabular-nums" type="number" min={low} max={high} value={demand}
                    onChange={(e) => { reset(); setDemand(e.target.value); }} />
                </div>
                <input type="range" aria-label="Demand slider" min={low} max={high} step={50} value={Number(demand) || low}
                  onChange={(e) => { reset(); setDemand(e.target.value); }} className="mt-3 block w-full accent-[var(--brand)]" />
                <p className="mt-1 flex justify-between text-[0.8125rem] tabular-nums text-muted"><span>{low}</span><span>{high.toLocaleString("en-US")}</span></p>
              </div>
              {osm ? (
                <label className="block text-sm font-semibold">
                  Road closure
                  <select className="control mt-1.5 font-normal" value={edge} onChange={(e) => selectEdge(e.target.value)}>
                    <option value="">All roads open</option>
                    {network.eligible_closures.map((e) => (
                      <option key={e} value={e}>
                        {e}
                      </option>
                    ))}
                  </select>
                </label>
              ) : (
                <label className={cn("flex cursor-pointer items-center justify-between gap-3 rounded-control border px-3.5 py-3 font-semibold transition-colors",
                  edge ? "border-closed bg-closed-soft" : "border-line-strong")}>
                  Close road A–B
                  <input
                    type="checkbox"
                    aria-label="Close road A–B"
                    className="h-6 w-11 shrink-0 cursor-pointer appearance-none rounded-full bg-line-strong p-1 transition-colors before:block before:size-4 before:rounded-full before:bg-white before:transition-transform checked:bg-closed checked:before:translate-x-5"
                    checked={!!edge}
                    onChange={(e) => selectEdge(e.target.checked ? "AB" : "")}
                  />
                </label>
              )}
              <label className="flex items-center justify-between gap-3 text-sm font-semibold">
                Seed
                <input className="control !w-32 text-right font-normal tabular-nums" type="number" min={0} max={2147483647} value={seed}
                  onChange={(e) => { reset(); setSeed(e.target.value); }} />
              </label>
              {!valid && <p role="alert" className="text-sm font-semibold text-danger">Use whole numbers within range and a seed from 0 to 2147483647.</p>}
              <div className="mt-auto space-y-2.5">
                <Button className="w-full" disabled={!valid || busy} onClick={() => run()}>
                  {busy && sending !== "ml" ? <LoaderCircle className="animate-spin" /> : <Play />}Run simulation
                </Button>
                {!osm && (
                  <Button className="w-full" variant="outline" disabled={!valid || busy} onClick={() => run(true)}>
                    {sending === "ml" ? <LoaderCircle className="animate-spin" /> : <ChartNoAxesCombined />}
                    ML estimate
                  </Button>
                )}
                <p className="text-center text-[0.8125rem] text-muted">15 min of demand, {osm ? 60 : 30} min run</p>
              </div>
            </div>
          </fieldset>
          <div className="min-w-0">
            {osm ? (
              <div className="panel h-full p-4">
                <NetworkMap network={network} selectedEdgeId={edge || null} onSelectEdge={selectEdge} />
              </div>
            ) : (
              <Road closed={!!edge} onToggle={() => selectEdge(edge ? "" : "AB")} />
            )}
          </div>
        </section>
        </>
      )}
      <div aria-live="polite" className="space-y-5">
        {id && <JobStatusPoller key={id} jobId={id} onTerminal={setTerminal} />}
        {error && <ErrorState message={error} />}
        {estimate && (
          <Panel title="Model estimate" label={<DataLabelBadge label="ml_estimate" />} aside="Within supported range">
            <dl className="grid gap-5 sm:grid-cols-3">
              {Object.entries(estimate.predictions).map(([k, v]) => (
                <Stat key={k} value={v.toFixed(2)} unit={estimate.units[k]}
                  name={k.replace(/_(kmh|s)$/, "").replaceAll("_", " ").replace(/^m/, "M")} />
              ))}
            </dl>
            <div className="mt-5 border-t border-line pt-4"><p className="max-w-4xl text-sm">
              The model ignores the random seed. The simple piecewise interpolation baseline was more
              accurate on both v1 validation and test data. On average in the v1 test, the model
              overestimated the increase in journey time from closing A–B by about 17 seconds.{" "}
              <a
                className="link"
                href="https://github.com/gayashan-indrasankha/TrafficTwin-AI/blob/main/docs/research/RQ1_MODEL_CARD.md"
              >
                RQ1 model card
              </a>
            </p></div>
            <p className="mt-2 text-[0.8125rem] text-muted">
              {estimate.model_id} · {estimate.model_version}
            </p>
          </Panel>
        )}
        {result && (
          <Panel title="Simulation result" label={<><DataLabelBadge label={result.label} /><span className="text-sm text-muted">Run {result.run_status}</span></>}
            aside={closedDone && edge ? (
              <Button asChild>
                <Link href={"/scenario/compare?open=" + encodeURIComponent(normal) + "&closed=" + encodeURIComponent(result.run_id)}>
                  Compare runs
                </Link>
              </Button>
            ) : null}>
            {result.run_status !== "completed" && (
              <p className="mb-4 font-semibold text-closed-ink">Incomplete trip data. Comparison requires completed runs.</p>
            )}
            <dl className="grid grid-cols-2 gap-5 lg:grid-cols-4">
              {mainMetrics.map((name) => <Stat key={name} name={name} value={metrics(result).find(([label]) => label === name)?.[1]} />)}
            </dl>
            <dl className="mt-5 grid grid-cols-2 gap-x-5 gap-y-3 border-t border-line pt-4 sm:grid-cols-4 xl:grid-cols-7">
              {metrics(result).filter(([label]) => !mainMetrics.includes(label)).map(([label, value]) => (
                <div key={label}>
                  <dt className="text-sm text-muted">{label}</dt>
                  <dd className="font-bold tabular-nums">{value}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-4 break-words text-[0.8125rem] text-muted">
              {result.run_id} · {result.sumo_version}
            </p>
          </Panel>
        )}
      </div>
    </div>
  );
}
