"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { Map as MapLibreMap } from "maplibre-gl";

import { DataLabelBadge } from "@/components/status/data-label-badge";
import type { NetworkSpec } from "@/lib/contracts/NetworkSpec";
import { mapStyle, setMapTheme } from "@/lib/map-style";
import { useIsDark } from "@/lib/theme";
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
  const dark = useIsDark();
  const darkRef = useRef(dark);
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
        style: mapStyle(darkRef.current),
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
            "line-color": ["case", ["get", "eligible"], "#00856a", "#7c8a86"],
            "line-width": 5,
          },
        });
        instance.addLayer({
          id: "selected-edge",
          type: "line",
          source: "network-edges",
          filter: ["==", ["get", "edgeId"], selectedRef.current ?? ""],
          paint: { "line-color": "#e8590c", "line-width": 9 },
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
    darkRef.current = dark;
    setMapTheme(mapRef.current, dark);
  }, [dark]);

  useEffect(() => {
    onSelectRef.current = onSelectEdge;
  }, [onSelectEdge]);

  return (
    <section aria-label="Network map" className="flex h-full flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
        <DataLabelBadge label={network.label} />
        <span>{network.attribution}</span>
      </div>
      <div ref={containerRef} aria-label="Map with network edges" className="min-h-80 flex-1 overflow-hidden rounded-control border border-line bg-sunken" />
      <p className="flex flex-wrap gap-x-4 text-sm text-muted">
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer" className="link font-medium">© OpenStreetMap contributors</a>
        {roadsReady && <span role="status">Network roads loaded</span>}
      </p>
      {error && <p role="status" className="text-sm font-medium text-closed-ink">{error}</p>}
      <div role="group" aria-label="Selectable edges" className="flex max-h-36 flex-wrap gap-2 overflow-y-auto">
        {network.edges.filter((edge) => selectableEdge(network, edge.id)).map((edge) => {
          return (
            <button
              key={edge.id}
              type="button"
              aria-pressed={selectedEdgeId === edge.id}
              onClick={() => onSelectEdge?.(edge.id)}
              className="rounded-[3px] border border-line-strong px-2.5 py-1 text-sm font-semibold tabular-nums hover:bg-sunken aria-pressed:border-closed aria-pressed:bg-closed aria-pressed:text-white dark:aria-pressed:text-[#1b1008]"
            >
              {edge.id}
            </button>
          );
        })}
      </div>
    </section>
  );
}
