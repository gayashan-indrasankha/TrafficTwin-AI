"use client";

import { useRef } from "react";
import { Menu } from "lucide-react";

import { LabelKey } from "./label-key";
import { Navigation } from "./navigation";

export function MobileNavigation() {
  const details = useRef<HTMLDetailsElement>(null);
  return (
    <details ref={details} className="lg:hidden">
      <summary className="flex size-10 list-none items-center justify-center rounded-control border border-line-strong [&::-webkit-details-marker]:hidden">
        <Menu aria-hidden="true" className="size-5" />
        <span className="sr-only">Open navigation</span>
      </summary>
      <div className="absolute inset-x-0 top-full z-40 max-h-[calc(100dvh-3.5rem)] overflow-y-auto bg-asphalt p-4 shadow-2xl">
        <Navigation onNavigate={() => { if (details.current) details.current.open = false; }} />
        <LabelKey />
      </div>
    </details>
  );
}
