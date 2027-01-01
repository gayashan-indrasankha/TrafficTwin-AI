import type { Metadata } from "next";
import "maplibre-gl/dist/maplibre-gl.css";
import type { ReactNode } from "react";

import { Breadcrumb } from "@/components/shell/breadcrumb";
import { BrandMark } from "@/components/shell/brand";
import { LabelKey } from "@/components/shell/label-key";
import { MobileNavigation } from "@/components/shell/mobile-navigation";
import { Navigation } from "@/components/shell/navigation";
import { ThemeToggle } from "@/components/shell/theme-toggle";
import { HealthStatus } from "@/components/status/health-status";
import { themeScript } from "@/lib/theme-script";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "TrafficTwin AI", template: "%s | TrafficTwin AI" },
  description: "Recorded traffic evidence, forecasts and road scenario tools.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" data-theme="light" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: themeScript }} /></head>
      <body>
        <a href="#main-content" className="sr-only fixed left-4 top-3 z-50 rounded-control bg-[#ffd24d] px-4 py-2 font-bold text-[#15211e] focus:not-sr-only">
          Skip to content
        </a>
        <div className="min-h-screen lg:grid lg:grid-cols-[15.5rem_minmax(0,1fr)]">
          <aside className="sticky top-0 hidden h-screen flex-col overflow-y-auto bg-asphalt px-3 py-5 text-white lg:flex">
            <div className="mb-7 flex items-center gap-3 px-3">
              <BrandMark />
              <p className="text-lg font-extrabold leading-tight tracking-[-0.01em]">TrafficTwin AI</p>
            </div>
            <Navigation />
            <LabelKey />
          </aside>

          <div className="min-w-0">
            <header className="sticky top-0 z-30 border-b border-line bg-surface">
              <div className="flex h-14 items-center justify-between gap-4 px-4 sm:px-8">
                <div className="flex items-center gap-3">
                  <MobileNavigation />
                  <span className="flex items-center gap-2 whitespace-nowrap text-lg font-extrabold tracking-[-0.01em] lg:hidden"><BrandMark className="size-7" />TrafficTwin AI</span>
                  <Breadcrumb />
                </div>
                <div className="flex items-center gap-2"><HealthStatus /><ThemeToggle /></div>
              </div>
            </header>
            <main id="main-content" tabIndex={-1} className="mx-auto max-w-[84rem] px-4 pb-16 pt-6 outline-none sm:px-8 sm:pt-8">
              {children}
            </main>
          </div>
        </div>
      </body>
    </html>
  );
}
