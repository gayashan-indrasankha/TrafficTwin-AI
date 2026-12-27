"use client";

import { useEffect, useRef } from "react";
import type { Map as MapLibreMap } from "maplibre-gl";
import type { GpsAggregate } from "@/lib/contracts/GpsAggregate";

function centre(cell: string): [number, number] {
  const match = /^porto-g01-(-?\d+)-(-?\d+)$/.exec(cell);
  if (!match) throw new Error("Invalid Porto cell");
  return [(Number(match[1]) + 0.5) / 100, (Number(match[2]) + 0.5) / 100];
}

export function GpsMap({ rows }: { rows: GpsAggregate[] }) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibreMap | null>(null);
  useEffect(() => {
    let disposed = false;
    import("maplibre-gl").then((lib) => {
      if (disposed || !container.current) return;
      lib.setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).toString());
      const instance = new lib.Map({
        container: container.current, center: [-8.61, 41.15], zoom: 10,
        style: { version: 8, sources: { osm: { type: "raster", tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"], tileSize: 256, attribution: "© OpenStreetMap contributors" } }, layers: [{ id: "osm", type: "raster", source: "osm" }] },
      });
      map.current = instance;
      instance.on("load", () => {
        const points = { type: "FeatureCollection" as const, features: rows.map((row) => ({ type: "Feature" as const, geometry: { type: "Point" as const, coordinates: centre(row.cell_id) }, properties: { speed: row.mean_speed_kmh, count: row.count, cell: row.cell_id } })) };
        instance.addSource("speeds", { type: "geojson", data: points });
        instance.addLayer({ id: "speeds", type: "circle", source: "speeds", paint: { "circle-radius": 7, "circle-color": ["interpolate", ["linear"], ["get", "speed"], 0, "#dc2626", 30, "#f59e0b", 60, "#16a34a"], "circle-stroke-width": 1, "circle-stroke-color": "#ffffff" } });
        instance.on("click", "speeds", (event) => {
          const properties = event.features?.[0]?.properties;
          if (properties) new lib.Popup().setLngLat(event.lngLat).setText(`${properties.cell}: ${Number(properties.speed).toFixed(1)} km/h (observed, ${properties.count} trips)`).addTo(instance);
        });
      });
    });
    return () => { disposed = true; map.current?.remove(); map.current = null; };
  }, [rows]);
  return <div ref={container} role="img" aria-label="Porto observed taxi mean speeds by cell" className="h-96 w-full rounded-lg" />;
}
