"use client";

import { useEffect, useRef, useState } from "react";
import type { SpeedSensor } from "@/lib/api/client";

export function SensorMap({ sensors, selected, onSelect, name = "SR-87 speed sensor map",
  attribution = "Observed station positions: PEMS-BAY 2017 metadata (CC BY 4.0)." }: {
  sensors: SpeedSensor[]; selected: string; onSelect: (id: string) => void; name?: string; attribution?: string;
}) {
  const container = useRef<HTMLDivElement>(null);
  const callback = useRef(onSelect);
  const selectedRef = useRef(selected);
  const buttons = useRef<HTMLButtonElement[]>([]);
  const [error, setError] = useState("");
  useEffect(() => { callback.current = onSelect; }, [onSelect]);
  useEffect(() => {
    let disposed = false;
    let dispose: (() => void) | undefined;
    import("maplibre-gl").then((lib) => {
      if (disposed || !container.current) return;
      lib.setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).toString());
      const map = new lib.Map({
        container: container.current, center: [-121.87, 37.288], zoom: 12,
        style: { version: 8, sources: { osm: { type: "raster", tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"], tileSize: 256, attribution: "© OpenStreetMap contributors" } }, layers: [{ id: "osm", type: "raster", source: "osm" }] },
      });
      dispose = () => map.remove();
      buttons.current = sensors.map((sensor) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = sensor.location_id;
        button.setAttribute("aria-label", `Select sensor ${sensor.location_id} on map`);
        button.className = "rounded border-2 border-blue-700 bg-white px-1 text-xs font-semibold text-blue-950 focus-visible:outline-2 focus-visible:outline-orange-600 aria-pressed:bg-orange-200";
        button.dataset.sensorId = sensor.location_id;
        button.onclick = () => callback.current(sensor.location_id);
        new lib.Marker({ element: button }).setLngLat([sensor.longitude, sensor.latitude]).addTo(map);
        return button;
      });
      for (const button of buttons.current) button.setAttribute("aria-pressed", String(button.dataset.sensorId === selectedRef.current));
      map.on("error", () => setError("Map tiles could not be loaded. Use the sensor selector below."));
    }).catch(() => { if (!disposed) setError("Map unavailable. Use the sensor selector below."); });
    return () => { disposed = true; dispose?.(); buttons.current = []; };
  }, [sensors]);
  useEffect(() => {
    selectedRef.current = selected;
    for (const button of buttons.current) button.setAttribute("aria-pressed", String(button.dataset.sensorId === selected));
  }, [selected]);
  return <section aria-label={name} className="space-y-2">
    <div ref={container} className="h-96 rounded-xl border bg-slate-100" aria-label="Mapped sensor locations" />
    <p className="text-sm text-slate-600">{attribution} <a className="underline" href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a></p>
    {error && <p role="status">{error}</p>}
  </section>;
}
