import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, checkHealth, getJobStatus } from "./client";

afterEach(() => vi.unstubAllGlobals());

describe("API client", () => {
  it("checks the same-origin health route", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ status: "ok" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await checkHealth();
    expect(fetchMock).toHaveBeenCalledWith("/api/v1/health", expect.objectContaining({ cache: "no-store" }));
  });

  it("accepts an empty successful health response", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    await expect(checkHealth()).resolves.toBeUndefined();
  });

  it("reports backend errors and does not claim success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ error: { code: "api_unavailable", message: "API is unavailable" } }), { status: 502 }),
      ),
    );
    await expect(checkHealth()).rejects.toMatchObject({ status: 502, code: "api_unavailable" });
  });

  it("rejects a job payload that conflicts with its requested ID", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ job_id: "other", state: "running" }), { status: 200 })),
    );
    await expect(getJobStatus("requested")).rejects.toEqual(
      new ApiError("Unexpected job status response", 502, "invalid_job_response"),
    );
  });

  it("rejects invalid progress before displaying it", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ job_id: "requested", state: "running", label: "simulated", progress: 2 }), { status: 200 }),
      ),
    );
    await expect(getJobStatus("requested")).rejects.toMatchObject({ code: "invalid_job_response" });
  });
});
