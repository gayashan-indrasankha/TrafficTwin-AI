import type { Map as MapLibreMap, StyleSpecification } from "maplibre-gl";

/** OpenStreetMap tiles in quiet colours, so the traffic data on top is easy to see. The dark theme uses the same tiles with light and dark swapped. */
function paint(dark: boolean) {
  return dark
    ? { "raster-saturation": -0.9, "raster-brightness-min": 0.82, "raster-brightness-max": 0.08, "raster-contrast": 0.05 }
    : { "raster-saturation": -0.82, "raster-brightness-min": 0.12, "raster-brightness-max": 1, "raster-contrast": -0.08 };
}

export const mapStyle = (dark: boolean): StyleSpecification => ({
  version: 8,
  sources: { osm: { type: "raster", tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"], tileSize: 256, attribution: "© OpenStreetMap contributors" } },
  layers: [{ id: "osm", type: "raster", source: "osm", paint: paint(dark) }],
});

export function setMapTheme(map: MapLibreMap | null, dark: boolean) {
  if (!map?.getLayer("osm")) return;
  for (const [name, value] of Object.entries(paint(dark))) map.setPaintProperty("osm", name as "raster-saturation", value);
}
