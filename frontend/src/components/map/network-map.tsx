"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { Map as MapLibreMap } from "maplibre-gl";

import { DataLabelBadge } from "@/components/status/data-label-badge";
import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";
import { networkFeatures, selectableEdge } from "./network-data";

type Props = {
  network: NetworkSpec;
  selectedEdgeId?: string | null;
  onSelectEdge?: (edgeId: string) => void;
};

export function NetworkMap({ network, selectedEdgeId = null, onSelectEdge }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const selectedRef = useRef(selectedEdgeId);
  const onSelectRef = useRef(onSelectEdge);
  const [error, setError] = useState<string | null>(null);
  const [roadsReady, setRoadsReady] = useState(false);
  const features = useMemo(() => networkFeatures(network), [network]);

  useEffect(() => {
    let disposed = false;
    let map: MapLibreMap | undefined;
    import("maplibre-gl").then((maplibre) => {
      if (disposed || !containerRef.current) return;
      setRoadsReady(false);
      setError(null);
      maplibre.setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).toString());
      const instance = new maplibre.Map({
        container: containerRef.current,
        style: {
          version: 8,
          sources: {
            osm: {
              type: "raster",
              tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
              tileSize: 256,
              attribution: "© OpenStreetMap contributors",
            },
          },
          layers: [{ id: "osm", type: "raster", source: "osm" }],
        },
        center: [0, 0],
        zoom: 12,
      });
      map = instance;
      mapRef.current = instance;
      instance.on("load", () => {
        if (disposed) return;
        instance.addSource("network-edges", { type: "geojson", data: features });
        instance.addLayer({
          id: "network-edges",
          type: "line",
          source: "network-edges",
          paint: {
            "line-color": ["case", ["get", "eligible"], "#1d4ed8", "#64748b"],
            "line-width": 5,
          },
        });
        instance.addLayer({
          id: "selected-edge",
          type: "line",
          source: "network-edges",
          filter: ["==", ["get", "edgeId"], selectedRef.current ?? ""],
          paint: { "line-color": "#f97316", "line-width": 9 },
        });
        const bounds = new maplibre.LngLatBounds();
        for (const feature of features.features) {
          for (const coordinate of feature.geometry.coordinates) {
            bounds.extend(coordinate as [number, number]);
          }
        }
        instance.fitBounds(bounds, { padding: 48, maxZoom: 14, duration: 0 });
      });
      instance.on("sourcedata", (event) => {
        if (
          event.sourceId === "network-edges" &&
          instance.isSourceLoaded("network-edges") &&
          instance.querySourceFeatures("network-edges").length > 0
        ) {
          setRoadsReady(true);
        }
      });
      instance.on("click", "network-edges", (event) => {
        const edgeId = event.features?.[0]?.properties?.edgeId;
        if (typeof edgeId === "string" && selectableEdge(network, edgeId)) onSelectRef.current?.(edgeId);
      });
      instance.on("error", (event) => {
        if (/worker/i.test(String(event.error))) {
          setError("Map worker failed to load. Road rendering is unavailable.");
        }
      });
    }).catch(() => setError("Map could not be loaded. Edge selection remains available below."));

    return () => {
      disposed = true;
      map?.remove();
      mapRef.current = null;
    };
  }, [features, network]);

  useEffect(() => {
    selectedRef.current = selectedEdgeId;
    if (mapRef.current?.getLayer("selected-edge")) {
      mapRef.current.setFilter("selected-edge", ["==", ["get", "edgeId"], selectedEdgeId ?? ""]);
    }
  }, [selectedEdgeId]);

  useEffect(() => {
    onSelectRef.current = onSelectEdge;
  }, [onSelectEdge]);

  return (
    <section aria-label="Network map" className="space-y-3">
      <div className="flex items-center gap-2 text-sm text-slate-600">
        <DataLabelBadge label={network.label} />
        <span>{network.attribution}</span>
      </div>
      <div ref={containerRef} aria-label="Map with network edges" className="h-80 overflow-hidden rounded-xl border border-slate-200 bg-slate-100" />
      <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer" className="text-sm text-blue-700 underline">© OpenStreetMap contributors</a>
      {roadsReady && <p role="status" className="text-sm text-slate-600">Network roads loaded</p>}
      {error && <p role="status" className="text-sm text-amber-800">{error}</p>}
      <div aria-label="Selectable edges" className="flex flex-wrap gap-2">
        {network.edges.filter((edge) => selectableEdge(network, edge.id)).map((edge) => {
          return (
            <button
              key={edge.id}
              type="button"
              aria-pressed={selectedEdgeId === edge.id}
              onClick={() => onSelectEdge?.(edge.id)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium enabled:hover:bg-blue-50 enabled:focus-visible:outline-2 enabled:focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-50 aria-pressed:bg-orange-100 aria-pressed:border-orange-500"
            >
              {edge.id}
            </button>
          );
        })}
      </div>
    </section>
  );
}
