import type { Metadata } from "next";
import "maplibre-gl/dist/maplibre-gl.css";
import type { ReactNode } from "react";
import { Network } from "lucide-react";

import { HealthStatus } from "@/components/status/health-status";
import { MobileNavigation } from "@/components/shell/mobile-navigation";
import { Navigation } from "@/components/shell/navigation";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "TrafficTwin AI", template: "%s | TrafficTwin AI" },
  description: "Recorded traffic evidence, forecasts and road scenario tools.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <a
          href="#main-content"
          className="sr-only fixed left-4 top-4 z-50 rounded-lg bg-white px-4 py-2 font-semibold text-slate-950 shadow-lg focus:not-sr-only"
        >
          Skip to content
        </a>
        <div className="min-h-screen lg:grid lg:grid-cols-[264px_minmax(0,1fr)]">
          <aside className="hidden min-h-screen bg-slate-950 px-4 py-6 text-white lg:block">
            <div className="mb-10 flex items-center gap-3 px-3">
              <span className="flex size-10 items-center justify-center rounded-xl bg-blue-600">
                <Network aria-hidden="true" className="size-5" />
              </span>
              <div>
                <p className="text-base font-bold tracking-tight">TrafficTwin AI</p>
                <p className="text-xs text-slate-400">Research workspace</p>
              </div>
            </div>
            <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">Workspace</p>
            <Navigation />
            <p className="mt-12 border-t border-slate-800 px-3 pt-6 text-xs leading-5 text-slate-400">
              Recorded data and simulation are shown in separate workspaces.
            </p>
          </aside>

          <div className="min-w-0">
            <header className="border-b border-slate-200 bg-white/90 px-5 py-4 backdrop-blur sm:px-8 dark:border-slate-800 dark:bg-[#0f1b2d]">
              <div className="mx-auto flex max-w-6xl items-center dark:max-w-[100rem] justify-between gap-4">
                <div className="flex items-center gap-3">
                  <MobileNavigation />
                  <span className="font-bold tracking-tight text-slate-900 lg:hidden dark:text-white">TrafficTwin AI</span>
                  <span className="hidden text-sm font-medium text-slate-600 lg:inline dark:text-slate-300">Traffic decision support</span>
                </div>
                <HealthStatus />
              </div>
            </header>
            <main id="main-content" className="mx-auto max-w-6xl px-5 py-8 sm:px-8 sm:py-10 dark:max-w-[100rem] dark:sm:py-8">
              {children}
            </main>
          </div>
        </div>
      </body>
    </html>
  );
}
