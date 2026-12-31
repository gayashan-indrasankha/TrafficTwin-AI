"use client";

import { useCallback, useEffect, useState } from "react";
import { Play } from "lucide-react";

import { AnalysisResult } from "@/components/cctv/analysis-result";
import { FinalAccuracy } from "@/components/cctv/final-accuracy";
import { clock, versionName } from "@/components/cctv/format";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { JobStatusPoller } from "@/components/status/job-status-poller";
import { Button } from "@/components/ui/button";
import {
  getVideoOptions, listVideoAnalyses, startVideoAnalysis, uploadVideoClip, type VideoOptions, type VideoVersionId,
} from "@/lib/api/client";
import type { JobStatus } from "@/lib/contracts/JobStatus";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";

const message = (cause: unknown, fallback: string) => (cause instanceof Error ? cause.message : fallback);

export function CctvPage() {
  const [options, setOptions] = useState<VideoOptions | null>(null);
  const [analyses, setAnalyses] = useState<VideoAnalysis[]>([]);
  const [selected, setSelected] = useState("");
  const [version, setVersion] = useState<VideoVersionId>("finetuned");
  const [jobId, setJobId] = useState("");
  const [running, setRunning] = useState(false);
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

  return (
    <div className="max-w-5xl space-y-6">
      <header>
        <h1 className="text-3xl font-bold tracking-tight">CCTV Analytics</h1>
        <p className="mt-2 text-slate-600">
          Count vehicles by direction and type in a recorded clip from Pettah, Colombo. This is recorded video, not a live camera.
        </p>
      </header>

      <section aria-label="Count vehicles" className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
        <h2 className="font-semibold">Count vehicles</h2>
        {loadError ? <ErrorState message={loadError} onRetry={() => setReload((value) => value + 1)} /> : null}
        {!options && !loadError ? <LoadingState message="Loading approved clips…" /> : null}
        {options && clip ? (
          <>
            <p className="text-sm text-slate-600">
              Approved clip <strong>{clip.clip_id}</strong>, {clock(clip.section.start_s)} to {clock(clip.section.end_s)}. This
              part was also used to choose the settings, so its accuracy is better than on new video.
            </p>
            <fieldset disabled={running} className="space-y-2">
              <legend className="text-sm font-medium">Model version</legend>
              {options.versions.map((item) => (
                <label key={item.id} className="flex items-center gap-2 text-sm">
                  <input type="radio" name="version" checked={version === item.id} onChange={() => setVersion(item.id)} />
                  <span><strong>{item.name}</strong>: {item.description}</span>
                </label>
              ))}
            </fieldset>
            {!options.can_count ? (
              <p role="note" className="rounded-lg bg-slate-100 p-3 text-sm">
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
            <Button onClick={run} disabled={running || !options.can_count || !clip.available}>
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
              <select className="max-w-full rounded-lg border border-slate-300 bg-white p-2" value={analysis.analysis_id}
                onChange={(event) => setSelected(event.target.value)}>
                {analyses.map((item) => (
                  <option key={item.analysis_id} value={item.analysis_id}>{versionName(item.model_id)} ({item.analysis_id})</option>
                ))}
              </select>
            </label>
          ) : null}
          <AnalysisResult key={analysis.analysis_id} analysis={analysis} />
        </>
      ) : null}

      <FinalAccuracy />
    </div>
  );
}
