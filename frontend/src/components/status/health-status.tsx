"use client";

import { useEffect, useState } from "react";
import { CircleCheck, CircleOff, LoaderCircle } from "lucide-react";

import { checkHealth } from "@/lib/api/client";

export function HealthStatus() {
  const [state, setState] = useState<"loading" | "available" | "unavailable">("loading");

  useEffect(() => {
    const controller = new AbortController();
    checkHealth(controller.signal)
      .then(() => setState("available"))
      .catch(() => {
        if (!controller.signal.aborted) setState("unavailable");
      });
    return () => controller.abort();
  }, []);

  const content = {
    loading: { icon: LoaderCircle, text: "Checking API", classes: "text-slate-600 dark:text-slate-300" },
    available: { icon: CircleCheck, text: "API connected", classes: "text-emerald-800 dark:text-emerald-400" },
    unavailable: { icon: CircleOff, text: "API unavailable", classes: "text-amber-900 dark:text-amber-300" },
  }[state];
  const Icon = content.icon;

  return (
    <div role="status" aria-live="polite" className={`inline-flex items-center gap-2 text-sm font-medium ${content.classes}`}>
      <Icon aria-hidden="true" className={`size-4 ${state === "loading" ? "animate-spin" : ""}`} />
      {content.text}
    </div>
  );
}
