"use client";

import { useEffect, useState } from "react";

import type { JobStatus } from "@/lib/contracts/JobStatus";
import { getJobStatus } from "@/lib/api/client";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";

const TERMINAL_STATES = new Set<JobStatus["state"]>(["succeeded", "failed", "canceled"]);
const POLL_INTERVAL_MS = 2000;
// A heavy job can keep the server busy for some seconds, for example while it loads a model.
const MAX_FAILED_POLLS = 4;

/** The server did not answer in time. A clear refusal, such as an unknown job (404), is not temporary. */
function isTemporary(cause: unknown): boolean {
  const status = (cause as { status?: number } | null)?.status;
  return status === undefined || status >= 500;
}

export function JobStatusPoller({ jobId, onTerminal }: { jobId: string; onTerminal?: (job: JobStatus) => void }) {
  const [job, setJob] = useState<JobStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    let failures = 0;

    async function poll() {
      try {
        const result = await getJobStatus(jobId, controller.signal);
        if (controller.signal.aborted) return;
        setJob(result);
        setError(null);
        failures = 0;
        if (!TERMINAL_STATES.has(result.state)) timer = setTimeout(poll, POLL_INTERVAL_MS);
        else onTerminal?.(result);
      } catch (cause) {
        if (controller.signal.aborted) return;
        failures += 1;
        if (isTemporary(cause) && failures <= MAX_FAILED_POLLS) timer = setTimeout(poll, POLL_INTERVAL_MS);
        else setError(cause instanceof Error ? cause.message : "Job status is unavailable");
      }
    }

    void poll();
    return () => {
      controller.abort();
      if (timer) clearTimeout(timer);
    };
  }, [jobId, retry, onTerminal]);

  function tryAgain() {
    setError(null);
    setRetry((value) => value + 1);
  }

  if (error) return <ErrorState message={error} onRetry={tryAgain} />;
  if (!job) return <LoadingState message="Checking job status…" />;

  const progress = Math.round(job.progress * 100);
  return (
    <section aria-label="Job status" className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800/40">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Job status</p>
          <p className="mt-1 font-semibold text-slate-900 dark:text-white">{job.state[0].toUpperCase() + job.state.slice(1)}</p>
        </div>
        <DataLabelBadge label={job.label} />
      </div>
      <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700" role="progressbar" aria-label="Job progress" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}>
        <div className="h-full rounded-full bg-blue-600 transition-all" style={{ width: `${progress}%` }} />
      </div>
      <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{progress}% complete</p>
      {job.error ? <p role="alert" className="mt-3 text-sm text-rose-800 dark:text-rose-300">{job.error.message}</p> : null}
    </section>
  );
}
