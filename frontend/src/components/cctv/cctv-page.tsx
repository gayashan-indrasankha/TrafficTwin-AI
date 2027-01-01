"use client";

import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from "react";
import { Play } from "lucide-react";

import { AnalysisResult } from "@/components/cctv/analysis-result";
import { FinalAccuracy } from "@/components/cctv/final-accuracy";
import { clock, panel, versionName } from "@/components/cctv/format";
import { LiveMonitor, type LiveMonitorHandle } from "@/components/cctv/live-monitor";
import { SavedReplay } from "@/components/cctv/monitor";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { JobStatusPoller } from "@/components/status/job-status-poller";
import { Button } from "@/components/ui/button";
import {
  getVideoOptions, listVideoAnalyses, startVideoAnalysis, uploadVideoClip, type VideoOptions, type VideoVersionId,
} from "@/lib/api/client";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";
import { cn } from "@/lib/utils";

const message = (cause: unknown, fallback: string) => (cause instanceof Error ? cause.message : fallback);

const tabs = [{ id: "play", name: "Play and detect" }, { id: "saved", name: "Saved counts" }] as const;
type TabId = (typeof tabs)[number]["id"];

export function CctvPage() {
  const [tab, setTab] = useState<TabId>("play");
  const player = useRef<LiveMonitorHandle>(null);
  const [options, setOptions] = useState<VideoOptions | null>(null);
  const [analyses, setAnalyses] = useState<VideoAnalysis[]>([]);
  const [selected, setSelected] = useState("");
  const [version, setVersion] = useState<VideoVersionId>("finetuned");
  const [jobId, setJobId] = useState("");
  const [running, setRunning] = useState(false);
  const [live, setLive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    async function load() {
      try {
        const [offer, saved] = await Promise.all([getVideoOptions(signal), listVideoAnalyses(signal)]);
        if (signal.aborted) return;
        setOptions(offer);
        setAnalyses(saved);
        setLoadError("");
      } catch (cause) {
        if (!signal.aborted) setLoadError(message(cause, "Could not load the approved clips."));
      }
    }
    void load();
    return () => controller.abort();
  }, [reload]);

  const clip = options?.clips[0];

  async function run() {
    if (!clip) return;
    setRunning(true);
    setError("");
    setJobId("");
    try {
      setJobId((await startVideoAnalysis(clip.clip_id, version)).job_id);
    } catch (cause) {
      setError(message(cause, "Could not start counting."));
      setRunning(false);
    }
  }

  const finished = useCallback((job: JobStatus) => {
    setRunning(false);
    if (job.state !== "succeeded" || !job.result_ref) return; // the job status shows the reason
    setSelected(job.result_ref);
    setReload((value) => value + 1);
  }, []);

  async function upload(file: File | undefined) {
    if (!file || !options) return;
    setError("");
    if (file.size > options.upload_limits.max_mb * 1_000_000) {
      setError(`A clip can have at most ${options.upload_limits.max_mb} MB.`);
      return;
    }
    setUploading(true);
    try {
      await uploadVideoClip(file);
      setReload((value) => value + 1);
    } catch (cause) {
      setError(message(cause, "Could not upload the clip."));
    } finally {
      setUploading(false);
    }
  }

  // The newest analysis is shown until the user picks another one.
  const analysis = analyses.find((item) => item.analysis_id === selected) ?? analyses[0];

  // Without the detector or the clip nothing can be played, so only the saved counts are shown.
  const canPlay = Boolean(options?.can_count && clip?.available);
  const shown: TabId = canPlay ? tab : "saved";

  function open(next: TabId) {
    if (next !== "play") player.current?.leave();
    setTab(next);
  }

  function moveWithKeys(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const next = shown === "play" ? "saved" : "play"; // there are two tabs, so both keys go to the other one
    open(next);
    document.getElementById(`tab-${next}`)?.focus();
  }

  const saved = (
    <>
      <section aria-label="Count vehicles" className={panel}>
        <h2 className="font-semibold">Save a count with its replay</h2>
        {options && clip ? (
          <>
            <p className="text-sm text-slate-400">
              Approved clip <strong>{clip.clip_id}</strong>, {clock(clip.section.start_s)} to {clock(clip.section.end_s)}. The
              result is saved with a video and a comparison with the count by a person. This part was also used to choose the settings, so its accuracy is better than on new video.
            </p>
            <fieldset disabled={running || live} className="grid gap-3 md:grid-cols-3">
              <legend className="mb-2 text-sm font-medium">Model version</legend>
              {options.versions.map((item) => (
                <label key={item.id} className="flex cursor-pointer items-start gap-2 rounded-lg border border-slate-700 bg-slate-800/40 p-3 text-sm has-checked:border-sky-400 has-checked:bg-sky-500/15">
                  <input type="radio" name="version" checked={version === item.id} onChange={() => setVersion(item.id)} />
                  <span><strong>{item.name}</strong>: {item.description}</span>
                </label>
              ))}
            </fieldset>
            {!options.can_count ? (
              <p role="note" className="rounded-lg bg-slate-800 p-3 text-sm">
                Counting is not available on this computer, because the detector is not installed. The final test results
                below still are.
              </p>
            ) : !clip.available ? (
              <label className="block text-sm">
                The approved clip is not on this computer. Upload the prepared MP4 file (at most{" "}
                {options.upload_limits.max_mb} MB and {options.upload_limits.max_minutes} minutes). Other clips are refused.
                <input type="file" accept="video/mp4" disabled={uploading} className="mt-2 block"
                  onChange={(event) => void upload(event.target.files?.[0])} />
              </label>
            ) : null}
            {uploading ? <LoadingState message="Uploading and checking the clip…" /> : null}
            {live ? <p role="note" className="text-sm text-slate-300">Detection is still open in the other tab. Stop it there to run a count.</p> : null}
            <Button onClick={run} disabled={running || live || !options.can_count || !clip.available}>
              <Play />{running ? "Counting…" : "Run counting"}
            </Button>
          </>
        ) : null}
        {error ? <ErrorState message={error} /> : null}
        <div aria-live="polite">{jobId ? <JobStatusPoller key={jobId} jobId={jobId} onTerminal={finished} /> : null}</div>
      </section>

      {analysis ? (
        <>
          {analyses.length > 1 ? (
            <label className="flex flex-wrap items-center gap-2 text-sm font-medium">
              Saved analysis
              <select className="max-w-full rounded-lg border border-slate-600 bg-slate-800 p-2" value={analysis.analysis_id}
                onChange={(event) => setSelected(event.target.value)}>
                {analyses.map((item) => (
                  <option key={item.analysis_id} value={item.analysis_id}>{versionName(item.model_id)} ({item.analysis_id})</option>
                ))}
              </select>
            </label>
          ) : null}
          {shown === "saved" ? <SavedReplay key={`replay ${analysis.analysis_id}`} analysis={analysis} /> : null}
          <AnalysisResult key={analysis.analysis_id} analysis={analysis} />
        </>
      ) : <p className={`${panel} text-sm text-slate-300`}>No count is saved on this computer yet.</p>}
    </>
  );

  return (
    <div className="dark-page space-y-5">
      <header>
        <h1 className="text-3xl font-bold tracking-tight">CCTV Analytics</h1>
        <p className="mt-2 text-slate-400">
          Play a recorded clip from Pettah, Colombo. The system detects and counts the vehicles while it plays. This is recorded video, not a live camera.
        </p>
      </header>

      {loadError ? <ErrorState message={loadError} onRetry={() => setReload((value) => value + 1)} /> : null}
      {!options && !loadError ? <LoadingState message="Loading approved clips…" /> : null}

      {canPlay && options && clip ? (
        <>
          <div role="tablist" aria-label="CCTV views" onKeyDown={moveWithKeys} className="flex gap-1 border-b border-slate-700">
            {tabs.map(({ id, name }) => (
              <button key={id} id={`tab-${id}`} type="button" role="tab" aria-selected={shown === id} aria-controls={`panel-${id}`}
                tabIndex={shown === id ? 0 : -1} onClick={() => open(id)}
                className={cn(
                  "-mb-px border-b-2 px-4 py-2.5 text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400",
                  shown === id ? "border-sky-400 text-white" : "border-transparent text-slate-400 hover:text-slate-100",
                )}>{name}</button>
            ))}
          </div>
          <div id="panel-play" role="tabpanel" aria-labelledby="tab-play" hidden={shown !== "play"}>
            <LiveMonitor ref={player} clip={clip} versions={options.versions} version={version} onVersion={setVersion} blocked={running} onActive={setLive} />
          </div>
          <div id="panel-saved" role="tabpanel" aria-labelledby="tab-saved" hidden={shown !== "saved"} className="space-y-5">{saved}</div>
        </>
      ) : options ? saved : null}

      <FinalAccuracy />
    </div>
  );
}
