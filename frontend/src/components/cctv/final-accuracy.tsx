"use client";

import { useEffect, useState } from "react";

import { finalScores } from "@/components/cctv/format";
import { DataLabelBadge } from "@/components/status/data-label-badge";
import { ErrorState, LoadingState } from "@/components/status/feedback";
import { getFinalVideoAccuracy } from "@/lib/api/client";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";

const cell = "px-3 py-2 text-right tabular-nums";
const show = (value: number | null, digits = 2) => (value === null ? "Missing" : value.toFixed(digits));

/** The saved result of the single final test. Nothing on this page can run that test again. */
export function FinalAccuracy() {
  const [evaluation, setEvaluation] = useState<EvaluationArtifact | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    getFinalVideoAccuracy(controller.signal)
      .then((data) => { if (!controller.signal.aborted) setEvaluation(data); })
      .catch((cause) => {
        if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "The final test results are not available.");
      });
    return () => controller.abort();
  }, []);

  const versions = evaluation ? [...evaluation.baselines, evaluation].map((item) => finalScores(item.model_id, item.metrics)) : [];
  const manual = evaluation?.metrics.find((item) => item.metric === "manual_total" && !item.group)?.value;
  return (
    <section aria-label="Final test" className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="font-semibold">Final test of all versions</h2>
        {evaluation ? <DataLabelBadge label={evaluation.label} /> : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!evaluation && !error ? <LoadingState message="Loading the final test…" /> : null}
      {evaluation ? (
        <>
          <p className="text-sm text-slate-600">
            Each version was tested once on {evaluation.split}, a part that was not used for training or for choosing settings.
            People counted {manual ?? "Missing"} vehicles there <DataLabelBadge label="observed" />.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-slate-600"><tr>
                <th scope="col" className="px-3 py-2 text-left">Version</th>
                <th scope="col" className={cell}>Wrong per 15 s, by type</th>
                <th scope="col" className={cell}>Wrong per 15 s, all vehicles</th>
                <th scope="col" className={cell}>Vehicles counted</th>
                <th scope="col" className={cell}>Error of the total</th>
              </tr></thead>
              <tbody>{versions.map((item) => (
                <tr key={item.name} className="border-t border-slate-100">
                  <th scope="row" className="px-3 py-2 text-left font-medium">{item.name}</th>
                  <td className={cell}>{show(item.maeByType)}</td>
                  <td className={cell}>{show(item.mae)}</td>
                  <td className={cell}>{show(item.detected, 0)}</td>
                  <td className={cell}>{item.relativeError === null ? "Missing" : `${(item.relativeError * 100).toFixed(1)}%`}</td>
                </tr>))}
              </tbody>
            </table>
          </div>
          <p className="text-sm text-slate-600">
            Wrong vehicles are counted per 15 seconds and direction. The training frames and the test come from different parts of the
            same clip, so this result holds only for a later section of the same clip. It is not a result for another road.
          </p>
          <details className="text-sm text-slate-600">
            <summary className="cursor-pointer font-medium">Limits of this test</summary>
            <ul className="mt-2 list-disc space-y-1 pl-5">{evaluation.limitations.map((item) => <li key={item}>{item}</li>)}</ul>
          </details>
        </>
      ) : null}
    </section>
  );
}
