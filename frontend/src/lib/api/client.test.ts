import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, checkHealth, createSpeedForecast, getJobStatus } from "./client";

afterEach(() => vi.unstubAllGlobals());

describe("API client", () => {
  const forecastRequest = { schema_version: "1.0" as const, label: "forecast_replay" as const, source_id: "pems-bay", location_id: "401129",
    metric: "speed" as const, origin_utc: "2017-06-04T03:35:00Z", horizons_min: [15, 30, 60] as [15, 30, 60] };

  it("posts speed forecasts through the same-origin proxy and preserves API errors", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: { code: "unsupported_domain", message: "Origin outside test period" } }), { status: 422 }));
    vi.stubGlobal("fetch", fetchMock);
    await expect(createSpeedForecast(forecastRequest)).rejects.toMatchObject({ status: 422, code: "unsupported_domain" });
    expect(fetchMock).toHaveBeenCalledWith("/api/v1/forecasts", expect.objectContaining({ method: "POST", body: JSON.stringify(forecastRequest) }));
  });

  it("rejects mismatched forecast identities before displaying them", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ ...forecastRequest, location_id: "other" }), { status: 200 })));
    await expect(createSpeedForecast(forecastRequest)).rejects.toMatchObject({ code: "invalid_forecast_response" });
  });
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
