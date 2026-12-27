import Link from "next/link";
import { ArrowRight, Layers3 } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import { pages } from "@/lib/navigation";

export default function DashboardShell() {
  return (
    <div className="space-y-10">
      <section className="relative overflow-hidden rounded-3xl bg-slate-950 px-7 py-10 text-white sm:px-10 sm:py-12">
        <div aria-hidden="true" className="pointer-events-none absolute -right-24 -top-32 size-96 rounded-full bg-blue-600/25 blur-3xl" />
        <div aria-hidden="true" className="pointer-events-none absolute bottom-0 right-16 h-24 w-72 -skew-x-12 rounded-t-full bg-sky-400/10" />
        <div className="relative max-w-2xl">
          <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-blue-400/30 bg-blue-500/10 px-3 py-1 text-xs font-semibold uppercase tracking-widest text-blue-200">
            <Layers3 aria-hidden="true" className="size-4" />
            Project shell
          </p>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Traffic evidence in one workspace.</h1>
          <p className="mt-4 max-w-xl text-sm leading-7 text-slate-300 sm:text-base">
            Navigate to recorded observations, forecasts, scenario simulations and evaluation. Each module will show its
            own source, period and data label when connected.
          </p>
        </div>
      </section>

      <section aria-labelledby="modules-heading">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-blue-700">Explore</p>
            <h2 id="modules-heading" className="mt-1 text-2xl font-bold tracking-tight text-slate-950">Project modules</h2>
          </div>
          <p className="text-sm text-slate-600">Module content is not built yet.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {pages.filter((page) => page.href !== "/").map(({ href, title, description, icon: Icon }) => (
            <Card key={href} className="group transition-shadow hover:shadow-md">
              <CardContent className="flex h-full flex-col gap-4">
                <div className="flex size-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                  <Icon aria-hidden="true" className="size-5" />
                </div>
                <div className="flex-1">
                  <h3 className="text-base font-semibold text-slate-900">{title}</h3>
                  <p className="mt-1 text-sm leading-6 text-slate-600">{description}</p>
                </div>
                <Link
                  href={href}
                  className="inline-flex items-center gap-2 self-start rounded-md text-sm font-semibold text-blue-700 underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
                >
                  Open page <ArrowRight aria-hidden="true" className="size-4 transition-transform group-hover:translate-x-1" />
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}
