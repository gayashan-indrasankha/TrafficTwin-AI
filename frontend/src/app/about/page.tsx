import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "About & Reports" };

const modelCards = [
  { title: "RQ6 Porto travel-time model card", href: "https://github.com/gayashan-indrasankha/TrafficTwin-AI/blob/main/docs/research/RQ6_MODEL_CARD.md" },
];

export default function AboutPage() {
  return <div className="max-w-4xl space-y-8">
    <header><h1 className="text-3xl font-bold">About TrafficTwin AI</h1><p className="mt-2 text-slate-600">A research workspace for recorded traffic evidence, forecasts and road scenarios.</p></header>
    <section><h2 className="text-xl font-semibold">Method and architecture</h2>
      <p>Recorded Porto taxi, Bay Area sensor and team video data remain in separate workspaces. Offline ingestion prepares aggregate or model inputs. Versioned manifests and evaluation artifacts describe sources, splits, models and measured results. The FastAPI backend serves those artifacts to this web app. Scenario simulation uses SUMO in its own workspace.</p>
      <p className="mt-2">Models are selected using validation data and evaluated on held-out test data after selection. Screens label recorded observations, simulations, ML estimates, forecast replays and synthetic examples separately.</p>
    </section>
    <section><h2 className="text-xl font-semibold">Team contributions</h2>
      <ul className="mt-2 list-disc pl-6"><li>Gayashan: project coordination and video analytics.</li><li>Hesara: shared contracts, backend and sensor ingestion.</li><li>Yasith: shared evaluation and speed forecasting.</li><li>Lasal: corridor and scenario analysis.</li><li>Pasindu: Porto GPS, travel-time prediction and frontend.</li></ul>
    </section>
    <section><h2 className="text-xl font-semibold">Limits</h2>
      <p>Recorded data is historical. A model estimate is not a live traffic measurement. The Porto travel-time model applies only to supported cells and a user-supplied destination; its GPS-derived durations and missing road-network conditions limit accuracy. Dataset coverage and model quality vary by workspace. Read each model card before using a result.</p>
    </section>
    <section><h2 className="text-xl font-semibold">Model cards and evidence</h2>
      <ul className="mt-2 list-disc pl-6">{modelCards.map((card) => <li key={card.href}><a className="text-blue-700 underline" href={card.href}>{card.title}</a></li>)}</ul>
      <p className="mt-2">Browse the <Link className="text-blue-700 underline" href="/datasets">dataset manifests</Link> and <Link className="text-blue-700 underline" href="/evaluation">evaluation artifacts</Link> for available evidence.</p>
    </section>
  </div>;
}
