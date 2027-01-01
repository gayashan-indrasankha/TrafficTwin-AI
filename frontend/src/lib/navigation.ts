import {
  ChartNoAxesCombined, ChartSpline, Database, FileText, LayoutDashboard, MapPinned, SlidersHorizontal, TrafficCone, Video,
  type LucideIcon,
} from "lucide-react";

export type PageLink = { href: string; title: string; description: string; icon: LucideIcon };

export const navigation: { name: string; pages: PageLink[] }[] = [
  { name: "Overview", pages: [
    { href: "/", title: "Dashboard", description: "All places and results at a glance", icon: LayoutDashboard },
  ] },
  { name: "Traffic tools", pages: [
    { href: "/scenario", title: "Scenario Simulator", description: "Close a road and compare the traffic", icon: TrafficCone },
    { href: "/forecasting", title: "Forecasting", description: "Replay speed and flow forecasts", icon: ChartSpline },
    { href: "/gps-sensors", title: "GPS & Sensors", description: "Recorded taxi speeds and sensor readings", icon: MapPinned },
    { href: "/cctv", title: "CCTV Analytics", description: "Count vehicles in recorded video", icon: Video },
  ] },
  { name: "Evidence", pages: [
    { href: "/calibration", title: "SUMO & Calibration", description: "Simulation against real counts", icon: SlidersHorizontal },
    { href: "/evaluation", title: "Model Evaluation", description: "Models against simple baselines", icon: ChartNoAxesCombined },
    { href: "/datasets", title: "Dataset Explorer", description: "Sources, licences and splits", icon: Database },
    { href: "/about", title: "About & Reports", description: "Method, team and limits", icon: FileText },
  ] },
];

export const pages: PageLink[] = navigation.flatMap((group) => group.pages);

export const isActive = (href: string, pathname: string) => pathname === href || (href !== "/" && pathname.startsWith(`${href}/`));
