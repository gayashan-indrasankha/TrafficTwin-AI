import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { JobStatus } from "@/lib/contracts/JobStatus";
import { getJobStatus } from "@/lib/api/client";
import { JobStatusPoller } from "./job-status-poller";

vi.mock("@/lib/api/client", () => ({ getJobStatus: vi.fn() }));

const status: JobStatus = {
  schema_version: "1.0",
  label: "simulated",
  job_id: "test-job",
  type: "simulation",
  state: "running",
  progress: 0.5,
  error: null,
  result_ref: null,
  created_utc: "2026-12-24T00:00:00Z",
  started_utc: "2026-12-24T00:00:01Z",
  finished_utc: null,
};

beforeEach(() => vi.useFakeTimers());
afterEach(() => {
  vi.useRealTimers();
  vi.clearAllMocks();
});

async function flush() {
  await act(async () => {
    await Promise.resolve();
  });
}

describe("JobStatusPoller", () => {
  it("polls running jobs and stops after a terminal status", async () => {
    vi.mocked(getJobStatus)
      .mockResolvedValueOnce(status)
      .mockResolvedValueOnce({ ...status, state: "succeeded", progress: 1, finished_utc: "2026-12-24T00:00:02Z" });
    render(<JobStatusPoller jobId="test-job" />);
    expect(screen.getByText("Checking job status…")).toBeVisible();
    await flush();
    expect(screen.getByText("50% complete")).toBeVisible();
    expect(screen.getByText("Simulated")).toBeVisible();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(2000);
    });
    expect(screen.getByText("Succeeded")).toBeVisible();
    expect(screen.getByText("100% complete")).toBeVisible();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(6000);
    });
    expect(getJobStatus).toHaveBeenCalledTimes(2);
  });

  it("shows a request error and retries on demand", async () => {
    vi.mocked(getJobStatus).mockRejectedValueOnce(new Error("API unavailable")).mockResolvedValueOnce(status);
    render(<JobStatusPoller jobId="test-job" />);
    await flush();
    expect(screen.getByRole("alert")).toHaveTextContent("API unavailable");
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await flush();
    expect(screen.getByText("Running")).toBeVisible();
    expect(getJobStatus).toHaveBeenCalledTimes(2);
  });
});
