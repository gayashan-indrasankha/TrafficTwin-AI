"use client";

import { useEffect, useRef, useState } from "react";
import type { Map as MapLibreMap } from "maplibre-gl";

import type { SpeedSensor } from "@/lib/api/client";
import { mapStyle, setMapTheme } from "@/lib/map-style";
import { useIsDark } from "@/lib/theme";

export function SensorMap({ sensors, selected, onSelect, name = "SR-87 speed sensor map",
  attribution = "Observed station positions: PEMS-BAY 2017 metadata (CC BY 4.0)." }: {
  sensors: SpeedSensor[]; selected: string; onSelect: (id: string) => void; name?: string; attribution?: string;
}) {
  const container = useRef<HTMLDivElement>(null);
  const callback = useRef(onSelect);
  const selectedRef = useRef(selected);
  const buttons = useRef<HTMLButtonElement[]>([]);
  const mapRef = useRef<MapLibreMap | null>(null);
  const dark = useIsDark();
  const darkRef = useRef(dark);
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
        style: mapStyle(darkRef.current), cooperativeGestures: true,
      });
      mapRef.current = map;
      map.addControl(new lib.NavigationControl({ showCompass: false }), "top-right");
      if (sensors.length > 1) {
        const bounds = new lib.LngLatBounds();
        for (const sensor of sensors) bounds.extend([sensor.longitude, sensor.latitude]);
        map.fitBounds(bounds, { padding: 48, maxZoom: 14, duration: 0 });
      }
      dispose = () => { map.remove(); mapRef.current = null; };
      buttons.current = sensors.map((sensor) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = sensor.location_id;
        button.setAttribute("aria-label", `Select sensor ${sensor.location_id} on map`);
        button.className = "rounded-[3px] border-[1.5px] border-white bg-[#00674f] px-1.5 py-px text-xs font-bold tabular-nums text-white shadow-[0_0_0_1.5px_#00674f] hover:z-10 aria-pressed:z-10 aria-pressed:border-[#15211e] aria-pressed:bg-[#ffd24d] aria-pressed:text-[#15211e] aria-pressed:shadow-[0_0_0_1.5px_#ffd24d]";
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
  useEffect(() => { darkRef.current = dark; setMapTheme(mapRef.current, dark); }, [dark]);
  return <section aria-label={name} className="panel flex h-full flex-col overflow-hidden">
    <div ref={container} className="min-h-96 flex-1 bg-sunken" aria-label="Mapped sensor locations" />
    <p className="border-t border-line px-4 py-2.5 text-[0.8125rem] text-muted">{attribution} <a className="link font-medium" href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a></p>
    {error && <p role="status" className="px-4 pb-3 text-sm font-medium text-closed-ink">{error}</p>}
  </section>;
}
