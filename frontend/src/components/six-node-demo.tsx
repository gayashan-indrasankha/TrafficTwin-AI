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
  return <svg viewBox="0 0 440 164" role="img" aria-label={closed ? "A to B closed. Detour via C and D." : "Direct route via A and B open."}
    className="w-full rounded-xl bg-slate-50">
    <path d="M110 48V126H330V48" fill="none" stroke={closed ? "#2563eb" : "#cbd5e1"} strokeWidth="7" />
    <path d="M32 48H110M330 48H408" stroke="#2563eb" strokeWidth="7" />
    <path d="M110 48H330" stroke={closed ? "#be123c" : "#2563eb"} strokeDasharray={closed ? "8 6" : undefined} strokeWidth="7" />
    <text x="220" y="26" textAnchor="middle" fontSize="13" fill={closed ? "#9f1239" : "#1e40af"}>{closed ? "Closed" : "Open"}</text>
    {[[32,48],[110,48],[330,48],[408,48],[110,126],[330,126]].map(([x,y],i)=>
      <g key={i}><circle cx={x} cy={y} r="16" fill="white" stroke="#334155" strokeWidth="2" />
        <text x={x} y={y+5} fontSize="14" fontWeight="600" textAnchor="middle">{"SABTCD"[i]}</text></g>)}
  </svg>;
}

export function SixNodeDemo() {
  const [closed,setClosed] = useState(false);
  const [sending,setSending] = useState(false);
  const [id,setId] = useState("");
  const [terminal,setTerminal] = useState<JobStatus | null>(null);
  const [result,setResult] = useState<SimulationResult | null>(null);
  const [error,setError] = useState("");
  const busy = sending || (!!id && !terminal) || (terminal?.state === "succeeded" && !result && !error);

  useEffect(() => {
    if (terminal?.state !== "succeeded") return;
    const controller = new AbortController();
    const signal = controller.signal;
    async function load(ref: string | null) {
      try {
        if (!ref) throw new Error("Missing result reference.");
        const data = await getSimulation(ref,signal);
        if (!signal.aborted) setResult(data);
      } catch {
        if (!signal.aborted) setError("Could not retrieve the simulation result.");
      }
    }
    void load(terminal.result_ref);
    return () => controller.abort();
  }, [terminal]);

  async function run() {
    setSending(true);
    setError("");
    setTerminal(null);
    setResult(null);
    setId("");
    try {
      const job = await startSimulation({
        schema_version:"1.0", label:"synthetic", network_id:"six-node", network_version:"six-node-v1",
        closed_edges:closed ? ["AB"] : [], seed:42, sim_end_s:1800, route_policy:"shortest", demand_vph:600,
      });
      setId(job.job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start the simulation.");
    } finally {
      setSending(false);
    }
  }

  return <div className="max-w-4xl space-y-6">
    <header><h1 className="text-3xl font-bold tracking-tight">Scenario Simulator</h1>
      <p className="mt-2 text-slate-600">Run a six-node SUMO scenario from S to T and see how a closure changes the route.</p></header>
    <section className="grid gap-6 rounded-2xl border border-slate-200 bg-white p-6 md:grid-cols-2">
      <div className="space-y-4">
        <div className="flex items-center gap-3"><h2 className="font-semibold">Six-node network</h2><DataLabelBadge label="synthetic" /></div>
        <p className="text-sm text-slate-600">600 vehicles/hour for 15 minutes · 30-minute simulation · seed 42</p>
        <label className="flex items-center gap-2"><input type="checkbox" checked={closed} disabled={busy}
          onChange={e=>{setClosed(e.target.checked);setId("");setResult(null);setTerminal(null);setError("");}} />Close road A–B</label>
        <Button disabled={busy} onClick={run}><Play />{busy ? "Running simulation…" : "Run simulation"}</Button>
      </div>
      <div className="self-center"><Road closed={closed} /></div>
    </section>
    <div aria-live="polite" className="space-y-4">
      {id && <JobStatusPoller key={id} jobId={id} onTerminal={setTerminal} />}
      {error && <p role="alert" className="text-rose-800">{error}</p>}
      {result && <section className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center gap-3"><h2 className="font-semibold">Simulation result</h2>
          <DataLabelBadge label={result.label} /><span>Run {result.run_status}</span></div>
        <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
          {Object.entries({"Loaded":result.loaded,"Arrived":result.arrived,"Via detour":result.trips_via_detour,
            "Mean delay":result.mean_total_delay_s == null ? "Unavailable" : result.mean_total_delay_s.toFixed(1)+" s"}).map(([k,v])=>
            <div key={k}><dt className="text-sm text-slate-600">{k}</dt><dd className="text-xl font-semibold tabular-nums">{v}</dd></div>)}
        </dl>
        <p className="mt-4 break-words text-xs text-slate-500">{result.run_id} · {result.sumo_version}</p>
      </section>}
    </div>
  </div>;
}
