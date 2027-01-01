import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { EmptyState } from "@/components/status/feedback";
import { Button } from "@/components/ui/button";
import { CctvPage } from "@/components/cctv/cctv-page";
import { GpsSensorsPage } from "@/components/sensors/sensors-page";
import { SixNodeDemo } from "@/components/six-node-demo";
import { ForecastingPage } from "@/components/forecasting/forecasting-page";
import { CalibrationPage } from "@/components/calibration/calibration-page";
import { EvaluationPage } from "@/components/evaluation/evaluation-page";
import { DatasetPage } from "@/components/datasets/dataset-page";
import { pages } from "@/lib/navigation";

type PageProps = { params: Promise<{ slug: string }> };

export function generateStaticParams() {
  return pages.filter((page) => page.href !== "/" && page.href !== "/about").map((page) => ({ slug: page.href.slice(1) }));
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { slug } = await params;
  const page = pages.find((item) => item.href === `/${slug}`);
  return { title: page?.title ?? "Page not found" };
}

export default async function ModuleShellPage({ params }: PageProps) {
  const { slug } = await params;
  const page = pages.find((item) => item.href === `/${slug}`);
  if (!page || page.href === "/" || page.href === "/about") notFound();
  if (slug === "cctv") return <CctvPage />;
  if (slug === "gps-sensors") return <GpsSensorsPage />;
  if (slug === "scenario") return <SixNodeDemo />;
  if (slug === "forecasting") return <ForecastingPage />;
  if (slug === "calibration") return <CalibrationPage />;
  if (slug === "evaluation") return <EvaluationPage />;
  if (slug === "datasets") return <DatasetPage />;

  return (
    <div className="space-y-8">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-blue-700">Module workspace</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">{page.title}</h1>
        <p className="mt-2 text-slate-600">{page.description}</p>
      </div>
      <EmptyState
        title="Not built yet"
        description="The navigation and layout are ready. This module's owner will add its data, controls and evidence here."
      />
      <Button asChild variant="outline"><Link href="/">Back to dashboard</Link></Button>
    </div>
  );
}
