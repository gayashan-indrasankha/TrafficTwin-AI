import { places, type PlaceId } from "@/lib/places";
import type { DatasetManifest } from "@/lib/contracts/DatasetManifest";

/** The place of a dataset, from the geography that its manifest records. */
export function placeOf(manifest: Pick<DatasetManifest, "geography" | "dataset_id">): PlaceId | null {
  if (/porto/i.test(manifest.geography)) return "porto";
  if (/colombo|sri lanka/i.test(manifest.geography)) return "team-cctv";
  if (/six-node/i.test(manifest.geography)) return "six-node";
  if (/bay area|sr-87|california/i.test(manifest.geography)) return "bay-area";
  return null;
}

const yearMs = 365.25 * 86_400_000;

/** When each place was recorded. The gaps show why the places cannot be joined. */
export function Periods({ datasets }: { datasets: DatasetManifest[] }) {
  const recorded = datasets.flatMap((item) => {
    const place = placeOf(item);
    return item.label === "observed" && item.period && place ? [{ place, start: Date.parse(item.period.start_utc), end: Date.parse(item.period.end_utc) }] : [];
  });
  if (recorded.length < 2) return null;
  const first = new Date(Math.min(...recorded.map((item) => item.start))).getUTCFullYear();
  const last = new Date(Math.max(...recorded.map((item) => item.end))).getUTCFullYear() + 1;
  const from = Date.UTC(first), span = Date.UTC(last) - from;
  const at = (time: number) => (100 * (time - from)) / span;
  const rows = [...new Set(recorded.map((item) => item.place))];
  const years = Array.from({ length: last - first }, (_, index) => first + index);
  return (
    <section aria-label="Recording periods" className="panel p-5">
      <h2 className="text-base font-bold">When the data was recorded</h2>
      <div className="mt-3 overflow-x-auto"><div className="min-w-[36rem] space-y-1.5">
        {rows.map((place) => (
          <div key={place} className="grid grid-cols-[7rem_minmax(0,1fr)] items-center gap-3 text-sm">
            <span className="font-semibold">{places[place].name}</span>
            <span aria-hidden="true" className="relative block h-6 bg-sunken">
              {recorded.filter((item) => item.place === place).map((item, index) => (
                <span key={index} className="absolute inset-y-0 min-w-1.5 rounded-[1px]" style={{ left: `min(${at(item.start)}%, calc(100% - 0.375rem))`, width: `${(100 * Math.max(item.end - item.start, yearMs / 40)) / span}%`, background: places[place].color }} />
              ))}
            </span>
          </div>
        ))}
        <div className="grid grid-cols-[7rem_minmax(0,1fr)] gap-3 text-xs tabular-nums text-muted"><span />
          <span className="grid" style={{ gridTemplateColumns: `repeat(${years.length}, minmax(0, 1fr))` }}>{years.map((year) => <span key={year}>{year}</span>)}</span></div>
      </div></div>
    </section>
  );
}
