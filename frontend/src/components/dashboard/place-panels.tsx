"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { axisStyle, tooltipStyle } from "@/components/charts/shared-charts";
import { corner, speedColor } from "@/components/gps/cells";
import { StationStrip } from "@/components/map/station-strip";
import { Road } from "@/components/scenario/route";
import { PlaceSign } from "@/components/shell/place-sign";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import type { GpsAggregate } from "@/lib/contracts/GpsAggregate";
import type { Observation } from "@/lib/contracts/Observation";
import type { PlaceId } from "@/lib/places";
import { cn } from "@/lib/utils";

// One ordinary recorded weekday and one ordinary hour. The day starts at midnight in San José, which is 07:00 UTC.
const day = { station: "400654", start: "2019-06-04T07:00:00Z", end: "2019-06-05T07:00:00Z" };
const portoHour = "2013-07-01T13:00:00Z";

function useSaved<T>(path: string, read: (body: unknown) => T | null) {
  const [state, setState] = useState<{ data: T | null; done: boolean }>({ data: null, done: false });
  useEffect(() => {
    const controller = new AbortController();
    fetch(path, { cache: "no-store", signal: controller.signal })
      .then(async (response) => (response.ok ? read(await response.json()) : null))
      .catch(() => null)
      .then((data) => { if (!controller.signal.aborted) setState({ data, done: true }); });
    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- every caller passes a fixed reader
  }, [path]);
  return state;
}

const list = <T,>(key: string) => (body: unknown) => {
  const value = (body as Record<string, unknown> | null)?.[key];
  return Array.isArray(value) && value.length ? (value as T[]) : null;
};
const readObservations = list<Observation>("observations");
const readStations = list<string>("stations");
const readCells = list<GpsAggregate>("aggregates");

function PlacePanel({ place, title, links, children, className }: {
  place: PlaceId; title: string; links: { href: string; text: string }[]; children: React.ReactNode; className?: string;
}) {
  return (
    <section aria-label={title} className={cn("panel flex flex-col", className)}>
      <div className="flex flex-wrap items-center justify-between gap-3 px-5 pt-5">
        <PlaceSign place={place} />
        <p className="flex flex-wrap gap-x-5 gap-y-1">
          {links.map((item) => (
            <Link key={item.href} href={item.href} className="inline-flex items-center gap-1 text-sm font-bold text-link hover:underline">
              {item.text}<ArrowRight aria-hidden="true" className="size-3.5" />
            </Link>
          ))}
        </p>
      </div>
      <div className="flex flex-1 flex-col px-5 pb-5 pt-4">{children}</div>
    </section>
  );
}

const Waiting = ({ done }: { done: boolean }) => <p className="flex flex-1 items-center text-sm text-muted">{done ? "Not available on this computer." : "Loading…"}</p>;
const pacificHour = (ms: number) => new Date(ms - 7 * 3600_000).toISOString().slice(11, 16);

function Freeway() {
  const stations = useSaved("/api/v1/observations/options", readStations);
  const flow = useSaved(`/api/v1/observations?${new URLSearchParams({ workspace: "bay-area", location_id: day.station, metric: "flow", start_utc: day.start, end_utc: day.end })}`, readObservations);
  const points = flow.data?.map((item) => ({ time: Date.parse(item.timestamp_utc), flow: item.value }));
  const start = Date.parse(day.start);
  return (
    <PlacePanel place="bay-area" title="SR-87 freeway sensors" className="xl:col-span-8" links={[
      { href: "/forecasting", text: "Forecast" }, { href: "/gps-sensors", text: "Sensor readings" }, { href: "/calibration", text: "Calibration" }]}>
      {stations.data ? <StationStrip stations={stations.data} selected={day.station} name="Freeway stations from south to north" /> : null}
      <p className="mb-2 mt-5 flex flex-wrap items-center gap-2 text-sm"><span className="font-bold">Vehicles per 5 minutes at station {day.station}</span><DataLabelBadge label="observed" />
        <span className="text-muted">Tuesday 4 June 2019, local time</span></p>
      {points ? (
        <div className="h-56 w-full" role="img" aria-label="Recorded flow over one day">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={points} margin={{ top: 6, right: 6, left: -14, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--line)" />
              <XAxis dataKey="time" type="number" domain={[start, start + 86_400_000]} ticks={[0, 4, 8, 12, 16, 20, 24].map((hour) => start + hour * 3600_000)}
                tickFormatter={(value) => (value === start + 86_400_000 ? "24:00" : pacificHour(value))} {...axisStyle} />
              <YAxis {...axisStyle} axisLine={false} />
              <Tooltip {...tooltipStyle} labelFormatter={(value) => pacificHour(Number(value))} formatter={(value) => [`${value} vehicles`, "Recorded"]} />
              <Area dataKey="flow" type="stepAfter" stroke="var(--observed)" strokeWidth={1.75} fill="var(--observed)" fillOpacity={0.14} connectNulls={false} isAnimationActive={false} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      ) : <Waiting done={flow.done} />}
    </PlacePanel>
  );
}

function TestRoad() {
  const [closed, setClosed] = useState(false);
  return (
    <PlacePanel place="six-node" title="Six-node test road" className="xl:col-span-4" links={[{ href: "/scenario", text: "Simulate" }]}>
      <div className="flex-1"><Road closed={closed} compact /></div>
      <button type="button" aria-pressed={closed} onClick={() => setClosed(!closed)}
        className="mt-3 h-9 self-start rounded-control border border-line-strong px-3 text-sm font-bold hover:bg-sunken aria-pressed:border-closed aria-pressed:bg-closed-soft">
        {closed ? "Open the main road" : "Close the main road"}
      </button>
      <p className="mt-3 text-sm text-muted">A schematic of the road that SUMO simulates. Compare both cases in the simulator.</p>
    </PlacePanel>
  );
}

function Taxis() {
  const { data, done } = useSaved(`/api/v1/gps/aggregates?${new URLSearchParams({ hour_utc: portoHour })}`, readCells);
  const cells = data?.map((item) => ({ ...item, at: corner(item.cell_id) }));
  const xs = cells?.map((item) => item.at[0]) ?? [], ys = cells?.map((item) => item.at[1]) ?? [];
  const left = Math.min(...xs), top = Math.max(...ys);
  return (
    <PlacePanel place="porto" title="Porto taxis" className="xl:col-span-6" links={[{ href: "/gps-sensors", text: "Taxi map" }]}>
      <p className="flex flex-wrap items-center gap-2 text-sm"><span className="font-bold">Mean taxi speed by start area, km/h</span><DataLabelBadge label="observed" />
        <span className="text-muted">1 July 2013, 13:00 UTC</span></p>
      {cells ? (
        <ul className="mt-3 grid flex-1 content-center justify-center gap-[3px]" aria-label="Speed in each area, drawn as on a map with north at the top"
          style={{ gridTemplateColumns: `repeat(${Math.max(...xs) - left + 1}, minmax(0, 3.25rem))` }}>
          {cells.map((item) => (
            <li key={item.cell_id} title={`${item.cell_id}: ${item.mean_speed_kmh.toFixed(1)} km/h, ${item.count} trips`}
              className="flex aspect-square items-center justify-center rounded-[2px] text-sm font-bold tabular-nums text-[#15211e]"
              style={{ gridColumn: item.at[0] - left + 1, gridRow: top - item.at[1] + 1, background: `color-mix(in srgb, ${speedColor(item.mean_speed_kmh)} 78%, #fff)` }}>
              {Math.round(item.mean_speed_kmh)}
            </li>
          ))}
        </ul>
      ) : <Waiting done={done} />}
      <p className="mt-3 text-sm text-muted">Each square is about 1 km. Areas with few trips are left out.</p>
    </PlacePanel>
  );
}

const typeNames: Record<string, string> = { car: "Car", three_wheeler: "Three-wheeler", motorcycle: "Motorcycle", bus: "Bus", truck: "Truck", other: "Other" };

function Video({ evaluation, done }: { evaluation?: EvaluationArtifact; done: boolean }) {
  const metrics = evaluation?.metrics ?? [];
  const read = (metric: string, group?: string) => metrics.find((item) => item.metric === metric && (item.group ?? undefined) === group)?.value;
  const types = Object.keys(typeNames).map((id) => ({ id, person: read("manual_total", `type:${id}`), model: read("detector_total", `type:${id}`) }))
    .filter((item): item is { id: string; person: number; model: number } => item.person !== undefined && item.model !== undefined && item.person + item.model > 0);
  const most = Math.max(...types.flatMap((item) => [item.person, item.model]), 1);
  return (
    <PlacePanel place="team-cctv" title="Pettah video" className="xl:col-span-6" links={[{ href: "/cctv", text: "Count vehicles" }]}>
      <p className="text-sm font-bold">Vehicles in two minutes of our own video, final test</p>
      <p className="mt-1.5 flex flex-wrap gap-x-5 gap-y-1 text-sm">
        <span className="inline-flex items-center gap-2"><DataLabelBadge label="observed" />counted by a person</span>
        <span className="inline-flex items-center gap-2"><DataLabelBadge label="ml_estimate" />counted by our model</span>
      </p>
      {types.length ? (
        <dl className="mt-4 flex-1 space-y-3">
          {types.map((item) => (
            <div key={item.id} className="grid grid-cols-[7rem_minmax(0,1fr)] items-center gap-3">
              <dt className="text-sm font-semibold">{typeNames[item.id]}</dt>
              <dd className="space-y-[3px]">
                {[["observed", item.person, "person"], ["ml-estimate", item.model, "model"]].map(([color, value, who]) => (
                  <span key={who} className="flex items-center gap-2 text-sm font-bold leading-none tabular-nums">
                    <span aria-hidden="true" className="h-3 rounded-[1px]" style={{ width: `${(Number(value) / most) * 86}%`, background: `var(--${color})` }} />
                    {value}<span className="sr-only"> counted by the {who}</span>
                  </span>
                ))}
              </dd>
            </div>
          ))}
        </dl>
      ) : <Waiting done={done} />}
      <p className="mt-3 text-sm text-muted">The test is a later part of the same clip that we used for training. It is not a result for another road.</p>
    </PlacePanel>
  );
}

/** One panel for each place. They share a page, but never a chart. */
export function PlacePanels({ evaluations, evaluationsDone }: { evaluations: EvaluationArtifact[] | null; evaluationsDone: boolean }) {
  const counting = evaluations?.find((item) => item.experiment === "RQ3" && item.model_id === "rf-detr-nano-pettah-A");
  return (
    <div className="grid gap-5 xl:grid-cols-12">
      <Freeway /><TestRoad /><Taxis /><Video evaluation={counting} done={evaluationsDone} />
    </div>
  );
}
