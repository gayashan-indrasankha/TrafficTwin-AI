"use client";

import { useRef } from "react";
import { Menu } from "lucide-react";

import { Navigation } from "./navigation";

export function MobileNavigation() {
  const details = useRef<HTMLDetailsElement>(null);

  return (
    <details ref={details} className="group relative lg:hidden">
      <summary className="flex size-10 cursor-pointer list-none items-center justify-center rounded-lg border border-slate-300 text-slate-800 dark:border-slate-600 dark:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 [&::-webkit-details-marker]:hidden">
        <Menu aria-hidden="true" className="size-5" />
        <span className="sr-only">Open navigation</span>
      </summary>
      <div className="absolute left-0 top-12 z-40 w-64 rounded-xl bg-slate-950 p-3 shadow-2xl">
        <Navigation
          onNavigate={() => {
            if (details.current) details.current.open = false;
          }}
        />
      </div>
    </details>
  );
}
