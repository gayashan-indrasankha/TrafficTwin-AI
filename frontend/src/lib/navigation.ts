import {
  Activity,
  ChartNoAxesCombined,
  Database,
  Info,
  LayoutDashboard,
  MapPinned,
  Route,
  SlidersHorizontal,
  Video,
  type LucideIcon,
} from "lucide-react";

export type PageLink = {
  href: string;
  title: string;
  description: string;
  icon: LucideIcon;
};

export const pages: PageLink[] = [
  { href: "/", title: "Dashboard", description: "Module entry points and data status", icon: LayoutDashboard },
  { href: "/scenario", title: "Scenario Simulator", description: "Simulate and compare road scenarios", icon: Route },
  { href: "/forecasting", title: "Forecasting", description: "Recorded speed and flow forecasts", icon: Activity },
  { href: "/gps-sensors", title: "GPS & Sensors", description: "Recorded observations by workspace", icon: MapPinned },
  { href: "/cctv", title: "CCTV Analytics", description: "Recorded video counts", icon: Video },
  { href: "/calibration", title: "SUMO & Calibration", description: "Simulation fitting and evidence", icon: SlidersHorizontal },
  { href: "/evaluation", title: "Model Evaluation", description: "Baselines, metrics and limitations", icon: ChartNoAxesCombined },
  { href: "/datasets", title: "Dataset Explorer", description: "Source and licence manifests", icon: Database },
  { href: "/about", title: "About & Reports", description: "Methods and project context", icon: Info },
];
