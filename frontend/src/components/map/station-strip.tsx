"use client";

import { cn } from "@/lib/utils";

/** The stations of one direction as a strip of road, in the order of driving. */
export function StationStrip({ stations, selected, onSelect, name = "Stations along the road" }: {
  stations: string[]; selected?: string; onSelect?: (id: string) => void; name?: string;
}) {
  return (
    <div role="group" aria-label={name} className="overflow-x-auto pb-1">
      <div className="relative min-w-[42rem] pt-9">
        <div aria-hidden="true" className="h-9 rounded-[3px] bg-[#35423e]">
          <div className="absolute inset-x-0 top-[calc(2.25rem+4px)] border-t-2 border-white/80" />
          <div className="absolute inset-x-0 top-[calc(2.25rem+17px)] border-t-2 border-dashed border-[#ffc629]" />
          <div className="absolute inset-x-0 top-[calc(2.25rem+30px)] border-t-2 border-white/80" />
        </div>
        <ol className="absolute inset-x-3 top-0 flex h-full justify-between">
          {stations.map((id) => {
            const active = id === selected;
            const mark = (
              <>
                <span className={cn("rounded-[3px] px-1.5 py-0.5 text-xs font-bold tabular-nums", active ? "bg-[#ffd24d] text-[#15211e]" : "text-muted")}>{id}</span>
                <span aria-hidden="true" className={cn("mt-[1.6rem] block size-3.5 rounded-full border-[3px]", active ? "border-[#15211e] bg-[#ffd24d]" : "border-white bg-[#35423e]")} />
              </>
            );
            return (
              <li key={id} className="flex">
                {onSelect ? (
                  <button type="button" aria-label={`Select station ${id}`} aria-pressed={active} onClick={() => onSelect(id)} className="flex flex-col items-center rounded-control hover:[&>span:first-child]:text-ink">{mark}</button>
                ) : <span className="flex flex-col items-center">{mark}</span>}
              </li>
            );
          })}
        </ol>
      </div>
    </div>
  );
}
