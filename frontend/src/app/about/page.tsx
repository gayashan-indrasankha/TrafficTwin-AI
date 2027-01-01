import Link from "next/link";
import type { Metadata } from "next";
import { ArrowRight, Boxes, Database, FileCheck2, MonitorSmartphone, Server, type LucideIcon } from "lucide-react";

import { PageHeader } from "@/components/shell/page-header";
import { PlaceSign } from "@/components/shell/place-sign";
import { Panel } from "@/components/ui/panel";
import type { PlaceId } from "@/lib/places";

export const metadata: Metadata = { title: "About & Reports" };

const research = "https://github.com/gayashan-indrasankha/TrafficTwin-AI/blob/main/docs/research/";

const questions = [
  { rq: "RQ1", owner: "Lasal", text: "Can a fast model give nearly the same answer as a SUMO simulation?", card: "RQ1_MODEL_CARD.md", title: "RQ1 six-node surrogate model card" },
  { rq: "RQ2", owner: "Yasith", text: "How well can we forecast speed 15, 30 and 60 minutes ahead?", card: "RQ2_MODEL_CARD.md", title: "RQ2 SR-87 speed forecasting model card" },
  { rq: "RQ3", owner: "Gayashan", text: "How accurately can a detector and a tracker count vehicles, and how much does training help?", card: "RQ3_MODEL_CARD.md", title: "RQ3 vehicle counting model card" },
  { rq: "RQ5", owner: "Hesara", text: "How well can we forecast flow 15, 30 and 60 minutes ahead?", card: "RQ5_MODEL_CARD.md", title: "RQ5 SR-87 flow model card" },
  { rq: "RQ6", owner: "Pasindu", text: "Can we predict the time of a trip from what is known at its start?", card: "RQ6_MODEL_CARD.md", title: "RQ6 Porto travel-time model card" },
];

const team = [
  { name: "Gayashan", work: "Backend skeleton, CI, vehicle detection and counting (RQ3), and project coordination." },
  { name: "Hesara", work: "Shared contracts, sensor ingestion, flow forecasting (RQ5), and calibration." },
  { name: "Lasal", work: "SUMO simulation, benchmark data, and scenario prediction models (RQ1)." },
  { name: "Pasindu", work: "GPS travel-time prediction (RQ6) and the frontend." },
  { name: "Yasith", work: "Shared evaluation, speed forecasting (RQ2), and the evaluation and dataset pages." },
];

const sources: { place: PlaceId; data: string; use: string }[] = [
  { place: "bay-area", data: "Freeway sensors", use: "Speed and flow forecasts, calibration" },
  { place: "porto", data: "Taxi GPS trips", use: "Area speeds, trip time" },
  { place: "team-cctv", data: "Our own video", use: "Vehicle counts" },
  { place: "six-node", data: "Artificial network", use: "Road closure runs" },
];

const steps: { icon: LucideIcon; name: string; text: string }[] = [
  { icon: Database, name: "Prepare", text: "Offline scripts clean each source alone and record its licence and version." },
  { icon: Boxes, name: "Model and simulate", text: "We train on the earlier data and select on validation data. SUMO runs the road scenarios." },
  { icon: FileCheck2, name: "Test", text: "The final model meets the test data once. The result is saved next to its baselines." },
  { icon: Server, name: "Serve", text: "A FastAPI backend reads the saved results and runs jobs." },
  { icon: MonitorSmartphone, name: "Show", text: "This Next.js website shows every number with its label." },
];

const limits = [
  "All recorded data is historical. Nothing here is a live traffic measurement.",
  "A result belongs to its own place and period. It does not show how the method works on another road.",
  "The Porto travel-time model works only for supported cells and needs the destination before the trip. Times come from GPS points, and road conditions are not known to it.",
  "Dataset coverage and model quality are different in each workspace. Read the model card before you use a result.",
];

export default function AboutPage() {
  return <div className="space-y-5">
    <PageHeader title="About TrafficTwin AI">
      A university research project by five students. It brings recorded traffic data, forecasts and road scenarios into one website, and it shows where every number comes from.
    </PageHeader>

    <Panel title="Method and architecture">
      <ul aria-label="Data sources" className="grid gap-px overflow-hidden rounded-control border border-line bg-line sm:grid-cols-2 xl:grid-cols-4">
        {sources.map((item) => <li key={item.place} className="bg-surface p-4">
          <PlaceSign place={item.place} />
          <p className="mt-3 font-bold">{item.data}</p><p className="text-sm text-muted">{item.use}</p>
        </li>)}
      </ul>
      <p className="mt-2 text-sm text-muted">Four separate workspaces. Their data is never joined.</p>
      <ol className="mt-6 grid gap-x-8 gap-y-5 sm:grid-cols-2 xl:grid-cols-5">
        {steps.map((step, index) => <li key={step.name} className="relative">
          <p className="flex items-center gap-2.5 font-bold"><step.icon aria-hidden="true" className="size-5 text-link" />{step.name}
            {index < steps.length - 1 ? <ArrowRight aria-hidden="true" className="absolute -right-6 top-1 hidden size-4 text-muted xl:block" /> : null}</p>
          <p className="mt-1.5 text-sm text-muted">{step.text}</p>
        </li>)}
      </ol>
    </Panel>

    <Panel title="Research questions and model cards" bodyClassName="p-0">
      <div className="overflow-x-auto"><table className="data-table">
        <thead><tr><th scope="col">Question</th><th scope="col"><span className="sr-only">Text</span></th><th scope="col">Owner</th><th scope="col">Evidence</th></tr></thead>
        <tbody>{questions.map((item) => <tr key={item.rq}>
          <th scope="row">{item.rq}</th><td className="min-w-64">{item.text}</td><td>{item.owner}</td>
          <td className="whitespace-nowrap"><a className="link" href={research + item.card} aria-label={item.title}>Model card</a></td>
        </tr>)}</tbody>
      </table></div>
      <p className="border-t border-line px-5 py-3.5 text-sm">Browse the <Link className="link" href="/datasets">dataset manifests</Link> and <Link className="link" href="/evaluation">evaluation artifacts</Link> for all saved evidence.</p>
    </Panel>

    <div className="grid items-start gap-5 lg:grid-cols-2">
      <Panel title="Team contributions" bodyClassName="py-2">
        <dl className="divide-y divide-line">{team.map((person) => <div key={person.name} className="grid gap-x-4 py-3 sm:grid-cols-[6.5rem_minmax(0,1fr)]">
          <dt className="font-bold">{person.name}</dt><dd className="text-sm leading-6 text-muted">{person.work}</dd></div>)}</dl>
      </Panel>
      <Panel title="Limits" bodyClassName="py-2">
        <ul className="divide-y divide-line">{limits.map((limit) => <li key={limit} className="py-3 text-sm leading-6">{limit}</li>)}</ul>
      </Panel>
    </div>
  </div>;
}
