import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** A framed part of a page with its title, its data label and an optional tool on the right. */
export function Panel({ title, label, aside, children, className, bodyClassName, name }: {
  title: ReactNode; label?: ReactNode; aside?: ReactNode; children: ReactNode; className?: string; bodyClassName?: string; name?: string;
}) {
  return (
    <section aria-label={name ?? (typeof title === "string" ? title : undefined)} className={cn("panel flex flex-col", className)}>
      <div className="panel-head">
        <h2 className="text-base font-bold">{title}</h2>{label}
        {aside ? <div className="ml-auto text-sm text-muted">{aside}</div> : null}
      </div>
      <div className={cn("flex-1 p-5", bodyClassName)}>{children}</div>
    </section>
  );
}

/** One number with its name. The unit is smaller, so the number is read first. */
export function Stat({ name, value, unit, note }: { name: ReactNode; value: ReactNode; unit?: string; note?: ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="text-sm text-muted">{name}</dt>
      <dd className="mt-0.5 text-2xl font-bold leading-tight tabular-nums">{value}{unit ? <span className="ml-1 text-sm font-semibold text-muted">{unit}</span> : null}</dd>
      {note ? <dd className="mt-1 text-[0.8125rem] text-muted">{note}</dd> : null}
    </div>
  );
}
