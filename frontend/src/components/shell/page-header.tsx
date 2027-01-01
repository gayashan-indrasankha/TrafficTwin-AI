import type { ReactNode } from "react";

import { PlaceSign } from "@/components/shell/place-sign";
import type { PlaceId } from "@/lib/places";

export function PageHeader({ title, children, place, actions }: {
  title: string; children?: ReactNode; place?: PlaceId; actions?: ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-start justify-between gap-x-8 gap-y-4">
      <div className="min-w-0 max-w-4xl flex-1 basis-80">
        <h1 className="text-[1.75rem] font-extrabold leading-tight tracking-[-0.015em]">{title}</h1>
        {children ? <div className="mt-1.5 text-base text-muted">{children}</div> : null}
      </div>
      {place || actions ? <div className="flex flex-wrap items-center gap-3">{actions}{place ? <PlaceSign place={place} /> : null}</div> : null}
    </header>
  );
}
