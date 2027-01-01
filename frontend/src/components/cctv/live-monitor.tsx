"use client";

import { useEffect, useImperativeHandle, useRef, useState, type Ref } from "react";
import { Pause, Play, Square, Video } from "lucide-react";

import { clock, panel, words } from "@/components/cctv/format";
import { CountPanels, look } from "@/components/cctv/monitor";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { Button } from "@/components/ui/button";
import type { VideoAccuracy, VideoOptions, VideoVersionId } from "@/lib/api/client";
import { playWithDetection, type LiveCrossing, type LiveFrame } from "@/lib/api/live-video";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";
import { cn } from "@/lib/utils";

const size = { width: 1280, height: 720 };
const recentCount = 6;
const wait = (ms: number) => new Promise((done) => setTimeout(done, ms));

/** Draws one frame with the boxes and lines that were found in exactly this frame. */
async function draw(canvas: HTMLCanvasElement | null, frame: LiveFrame, picture: Uint8Array<ArrayBuffer>) {
  const context = canvas?.getContext("2d");
  if (!context) return;
  const image = await createImageBitmap(new Blob([picture], { type: "image/jpeg" }));
  context.drawImage(image, 0, 0, size.width, size.height);
  image.close();
  context.lineWidth = 4;
  context.strokeStyle = "#fde047";
  for (const { points_px: [start, end] } of frame.lines) {
    context.beginPath();
    context.moveTo(...start);
    context.lineTo(...end);
    context.stroke();
  }
  context.font = "600 15px Arial, sans-serif";
  context.textBaseline = "middle";
  context.lineWidth = 3;
  for (const { box_px: [left, top, right, bottom], class: kind, track_id } of frame.boxes) {
    const { color } = look(kind);
    const text = `${words(kind)} ${track_id}`;
    context.strokeStyle = color;
    context.strokeRect(left, top, right - left, bottom - top);
    context.fillStyle = color;
    context.fillRect(left - 1, top - 20, context.measureText(text).width + 10, 20);
    context.fillStyle = "#07101d"; // dark text has enough contrast on all box colours
    context.fillText(text, left + 4, top - 10);
  }
}

type State = "idle" | "starting" | "playing" | "paused" | "finished" | "failed";

/** `leave` is called when another tab is opened: playing is paused and the counts stay, a start is cancelled. */
export type LiveMonitorHandle = { leave: () => void };

/** Plays the recording. The server detects the vehicles in every frame, and all numbers follow the video. */
export function LiveMonitor({ clip, versions, version, onVersion, blocked, onActive, ref }: {
  ref?: Ref<LiveMonitorHandle>;
  clip: VideoOptions["clips"][number]; versions: VideoOptions["versions"]; version: VideoVersionId;
  onVersion: (version: VideoVersionId) => void; blocked: boolean; onActive: (active: boolean) => void;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const run = useRef<AbortController | null>(null);
  const pause = useRef<{ waiting: Promise<void>; resume: () => void } | null>(null);
  const [state, setState] = useState<State>("idle");
  const [status, setStatus] = useState("");
  const [now, setNow] = useState({ time_s: clip.section.start_s, speed: 0, visible: 0 });
  const [counts, setCounts] = useState<VideoAnalysis["counts"]>([]);
  const [recent, setRecent] = useState<LiveCrossing[]>([]);
  const [accuracy, setAccuracy] = useState<VideoAccuracy | null>(null);
  const active = state === "starting" || state === "playing" || state === "paused";

  useEffect(() => () => run.current?.abort(), []); // leaving the page stops the detector

  const paused = () => pause.current?.waiting;

  async function start() {
    const controller = new AbortController();
    run.current = controller;
    pause.current = null;
    setState("starting");
    setStatus("Starting the detector");
    setCounts([]);
    setRecent([]);
    setAccuracy(null);
    onActive(true);
    let previous: number | null = null;
    let due = 0;
    let updated = 0;
    try {
      for await (const [message, picture] of await playWithDetection(clip.clip_id, version, controller.signal)) {
        await paused();
        if (controller.signal.aborted) return;
        if (message.type === "status") setStatus(message.message);
        else if (message.type === "error") throw new Error(message.message);
        else if (message.type === "done") {
          setAccuracy(message.accuracy);
          setState("finished");
          return;
        } else {
          // The server sets the pace. This only spreads out frames that waited during a pause.
          const step = previous === null ? 0 : (message.time_s - previous) * 1000;
          due = Math.max(due + step, performance.now() - 250);
          if (due - performance.now() > 4) await wait(due - performance.now());
          await draw(canvas.current, message, picture);
          if (controller.signal.aborted) return;
          if (previous === null) setState("playing");
          previous = message.time_s;
          if (message.counts) setCounts(message.counts);
          if (message.crossings.length) setRecent((old) => [...message.crossings.toReversed(), ...old].slice(0, recentCount));
          if (performance.now() - updated > 200) {
            updated = performance.now();
            setNow({ time_s: message.time_s, speed: message.speed, visible: message.boxes.length });
          }
        }
      }
      throw new Error("The detection stream stopped too early.");
    } catch (cause) {
      if (controller.signal.aborted) return;
      setStatus(cause instanceof Error ? cause.message : "Detection stopped.");
      setState("failed");
    } finally {
      if (run.current === controller) onActive(false);
      controller.abort();
    }
  }

  function toggle() {
    if (pause.current) {
      pause.current.resume();
      pause.current = null;
      setState("playing");
    } else {
      let resume = () => {};
      pause.current = { waiting: new Promise<void>((done) => { resume = done; }), resume };
      setState("paused");
    }
  }

  function stop() {
    run.current?.abort();
    pause.current?.resume();
    pause.current = null;
    setState("idle");
    onActive(false);
  }

  useImperativeHandle(ref, () => ({
    leave() {
      if (state === "playing") toggle();
      else if (state === "starting") stop();
    },
  }));

  const { start_s, end_s } = clip.section;
  const played = state === "finished" ? 100 : ((now.time_s - start_s) / (end_s - start_s)) * 100;
  const shown = state === "playing" || state === "paused";
  const label = accuracy?.detected_label ?? "ml_estimate";
  return (
    <CountPanels counts={counts} label={label}>
      <section aria-label="Detection during playback" className={cn(panel, "space-y-0 overflow-hidden p-0")}>
        <div className="flex flex-wrap items-center gap-3 px-4 py-3">
          <h2 className="flex items-center gap-2 font-semibold"><Video aria-hidden="true" className="size-4 text-sky-400" />Detection during playback</h2>
          <span className="rounded-md bg-slate-700/70 px-2 py-1 text-xs font-semibold text-slate-100">Recorded clip, not a live camera</span>
          <label className="ml-auto flex items-center gap-2 text-xs text-slate-300">
            Model
            <select value={version} disabled={active} onChange={(event) => onVersion(event.target.value as VideoVersionId)}
              className="rounded-lg border border-slate-600 bg-slate-800 px-2 py-1.5">
              {versions.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
        </div>
        <div className="relative aspect-video bg-black">
          <canvas ref={canvas} {...size} role="img" aria-label="Video with the vehicles that are detected now" className="size-full" />
          {shown || state === "finished" ? null : (
            <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-[#0a1322]/90 p-6 text-center">
              {state === "starting" ? <LoadingState message={`${status}…`} /> : null}
              {state === "failed" ? <ErrorState message={status} /> : null}
              {state !== "starting" ? (
                <>
                  <p className="max-w-md text-sm text-slate-300">
                    {blocked ? "A count is running in the Saved counts tab. Detection can start when it is finished."
                      : "Each frame goes through the detector right before you see it. The first start takes some seconds."}
                  </p>
                  <Button onClick={start} disabled={blocked}><Play />Play and detect</Button>
                </>
              ) : null}
            </div>
          )}
        </div>
        <div role="progressbar" aria-label="Played part of the clip" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(state === "idle" ? 0 : played)}
          className="h-1 bg-slate-800"><div className="h-full bg-sky-400" style={{ width: `${state === "idle" ? 0 : played}%` }} /></div>
        <div className="flex min-h-16 flex-wrap items-center gap-3 px-4 py-3 text-sm">
          {shown ? <Button onClick={toggle}>{state === "paused" ? <><Play />Continue</> : <><Pause />Pause</>}</Button> : null}
          {active ? <Button variant="outline" onClick={stop}><Square />Stop</Button> : null}
          {state === "finished" ? <Button onClick={start} disabled={blocked}><Play />Play again</Button> : null}
          {shown ? (
            <>
              <span className="tabular-nums text-slate-300">{clock(now.time_s)} of {clock(end_s)}</span>
              <span className="tabular-nums text-slate-300">{now.visible} vehicles in view</span>
              <DataLabelBadge label={label} />
              <span className="ml-auto text-xs tabular-nums text-slate-400">
                {state === "paused" ? "Paused" : now.speed >= 0.95 ? "Detecting in real time" : now.speed > 0 ? `Detecting at ${now.speed.toFixed(2)}× speed: this computer is slower than the video` : ""}
              </span>
            </>
          ) : null}
          {accuracy ? (
            <p className="flex flex-wrap items-center gap-2 text-slate-300">
              Counted by the system: <strong className="tabular-nums text-white">{accuracy.detected_total}</strong><DataLabelBadge label={accuracy.detected_label} />
              Counted by a person: <strong className="tabular-nums text-white">{accuracy.manual_total}</strong><DataLabelBadge label={accuracy.manual_label} />
            </p>
          ) : null}
        </div>
        <div className="border-t border-slate-800 px-4 py-3">
          <h3 className="flex items-center gap-3 text-sm font-semibold">Last counted vehicles <DataLabelBadge label={label} /></h3>
          {recent.length ? (
            <ul className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {recent.map((item) => {
                const { color, icon: Icon } = look(item.class);
                return (
                  <li key={`${item.track_id} ${item.zone_id}`} className="flex items-center gap-2 rounded-lg border-l-4 bg-slate-800/50 px-3 py-2 text-xs" style={{ borderColor: color }}>
                    <Icon aria-hidden="true" className="size-4 text-slate-300" />
                    <span>{words(item.class)} {item.track_id}, {words(item.zone_id)}, {item.direction}</span>
                    <span className="ml-auto tabular-nums text-slate-400">{clock(item.time_s)}</span>
                  </li>
                );
              })}
            </ul>
          ) : <p className="mt-2 text-xs text-slate-400">A vehicle appears here when it crosses a yellow line.</p>}
        </div>
      </section>
    </CountPanels>
  );
}
