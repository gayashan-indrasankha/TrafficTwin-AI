import type { Metadata } from "next";
import { notFound } from "next/navigation";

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
  if (slug === "cctv") return <CctvPage />;
  if (slug === "gps-sensors") return <GpsSensorsPage />;
  if (slug === "scenario") return <SixNodeDemo />;
  if (slug === "forecasting") return <ForecastingPage />;
  if (slug === "calibration") return <CalibrationPage />;
  if (slug === "evaluation") return <EvaluationPage />;
  if (slug === "datasets") return <DatasetPage />;
  notFound();
}
