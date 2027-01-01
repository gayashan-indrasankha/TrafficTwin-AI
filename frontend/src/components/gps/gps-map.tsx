"use client";

import { useEffect, useRef } from "react";
import type { GeoJSONSource, Map as MapLibreMap } from "maplibre-gl";
import type { GpsAggregate } from "@/lib/contracts/GpsAggregate";
import { mapStyle, setMapTheme } from "@/lib/map-style";
import { useIsDark } from "@/lib/theme";
import { outline, speedStops } from "./cells";

const cellShape = (id: string, properties: Record<string, unknown> = {}) =>
  ({ type: "Feature" as const, geometry: { type: "Polygon" as const, coordinates: [outline(id)] }, properties: { cell: id, ...properties } });
const known = (id: string) => /^porto-g01-(-?\d+)-(-?\d+)$/.test(id);

/** Each square is one origin cell. Choosing a square passes its name on, so nobody has to type it. */
export function GpsMap({ rows, origin = "", destination = "", onPick }: {
  rows: GpsAggregate[]; origin?: string; destination?: string; onPick?: (cell: string) => void;
}) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibreMap | null>(null);
  const pick = useRef(onPick);
  const dark = useIsDark();
  const darkRef = useRef(dark);
  const trip = useRef({ type: "FeatureCollection" as const, features: [] as ReturnType<typeof cellShape>[] });
  useEffect(() => { pick.current = onPick; }, [onPick]);
  useEffect(() => { darkRef.current = dark; setMapTheme(map.current, dark); }, [dark]);

  useEffect(() => {
    trip.current = { type: "FeatureCollection", features: [[origin, "origin"], [destination, "destination"]]
      .filter(([id]) => known(id)).map(([id, role]) => cellShape(id, { role })) };
    map.current?.getSource<GeoJSONSource>("trip")?.setData(trip.current);
  }, [origin, destination]);

  useEffect(() => {
    let disposed = false;
    import("maplibre-gl").then((lib) => {
      if (disposed || !container.current) return;
      lib.setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).toString());
      const instance = new lib.Map({ container: container.current, center: [-8.62, 41.16], zoom: 11, style: mapStyle(darkRef.current), cooperativeGestures: true });
      map.current = instance;
      instance.addControl(new lib.NavigationControl({ showCompass: false }), "top-right");
      if (rows.length) {
        const bounds = new lib.LngLatBounds();
        for (const row of rows) for (const point of outline(row.cell_id)) bounds.extend(point);
        instance.fitBounds(bounds, { padding: 56, maxZoom: 13, duration: 0 });
      }
      instance.on("load", () => {
        instance.addSource("speeds", { type: "geojson", data: { type: "FeatureCollection",
          features: rows.map((row) => cellShape(row.cell_id, { speed: row.mean_speed_kmh, count: row.count })) } });
        instance.addLayer({ id: "speeds", type: "fill", source: "speeds", paint: {
          "fill-color": ["interpolate", ["linear"], ["get", "speed"], ...speedStops.flat()], "fill-opacity": 0.72 } });
        instance.addLayer({ id: "speed-edges", type: "line", source: "speeds", paint: { "line-color": "#ffffff", "line-width": 1.5 } });
        instance.addSource("trip", { type: "geojson", data: trip.current });
        instance.addLayer({ id: "trip", type: "line", source: "trip", paint: {
          "line-color": ["match", ["get", "role"], "origin", "#15211e", "#1d5fd0"], "line-width": 4 } });
        const popup = new lib.Popup({ closeButton: false, closeOnClick: false });
        instance.on("mousemove", "speeds", (event) => {
          const properties = event.features?.[0]?.properties;
          if (!properties) return;
          instance.getCanvas().style.cursor = "pointer";
          popup.setLngLat(event.lngLat).setText(`${properties.cell}: ${Number(properties.speed).toFixed(1)} km/h (observed, ${properties.count} trips)`).addTo(instance);
        });
        instance.on("mouseleave", "speeds", () => { instance.getCanvas().style.cursor = ""; popup.remove(); });
        instance.on("click", "speeds", (event) => {
          const cell = event.features?.[0]?.properties?.cell;
          if (typeof cell === "string") pick.current?.(cell);
        });
      });
    });
    return () => { disposed = true; map.current?.remove(); map.current = null; };
  }, [rows]);
  return <div ref={container} role="img" aria-label="Porto observed taxi mean speeds by cell" className="h-full min-h-[26rem] w-full bg-sunken text-[#15211e]" />;
}
