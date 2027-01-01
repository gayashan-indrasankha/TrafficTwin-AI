// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

import { GET, POST } from "./route";

afterEach(() => vi.unstubAllGlobals());

const context = (path: string[]) => ({ params: Promise.resolve({ path }) });

describe("API proxy", () => {
  it("rejects a declared oversized request before reading or forwarding it", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    const request = new NextRequest("http://localhost/api/v1/video/analyses", {
      method: "POST", headers: { "content-length": "200000001" }, body: "test",
    });
    const response = await POST(request, context(["video", "analyses"]));
    expect(response.status).toBe(413);
    expect(request.bodyUsed).toBe(false);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("counts streamed bytes even without a declared length", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    const request = new NextRequest("http://localhost/api/v1/video/analyses", { method: "POST" });
    const chunk = new Uint8Array(1_000_000);
    let reads = 0;
    const body = new ReadableStream({
      pull(controller) {
        if (++reads > 201) controller.close();
        else controller.enqueue(chunk);
      },
    });
    Object.defineProperty(request, "body", { value: body });
    expect((await POST(request, context(["video", "analyses"]))).status).toBe(413);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("forwards binary POST bodies without decoding them", async () => {
    const bytes = new Uint8Array([0, 255, 128, 10]);
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);

    const request = new NextRequest("http://localhost/api/v1/videos", {
      method: "POST",
      headers: { "content-type": "application/octet-stream" },
      body: bytes,
    });
    const response = await POST(request, context(["videos"]));

    expect(response.status).toBe(204);
    const [, options] = fetchMock.mock.calls[0];
    expect(new Uint8Array(options.body)).toEqual(bytes);
    expect(options.headers.get("content-type")).toBe("application/octet-stream");
  });

  it("forwards Range and returns headers needed for partial content", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(new Uint8Array([1, 2, 3]), {
        status: 206,
        headers: {
          "content-type": "video/mp4",
          "content-range": "bytes 4-6/20",
          "accept-ranges": "bytes",
          "content-length": "3",
        },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const request = new NextRequest("http://localhost/api/v1/videos/clip.mp4", {
      headers: { range: "bytes=4-6" },
    });
    const response = await GET(request, context(["videos", "clip.mp4"]));

    expect(response.status).toBe(206);
    expect(fetchMock.mock.calls[0][1].headers.get("range")).toBe("bytes=4-6");
    expect(response.headers.get("content-range")).toBe("bytes 4-6/20");
    expect(response.headers.get("accept-ranges")).toBe("bytes");
    expect(response.headers.get("content-length")).toBe("3");
    expect(response.headers.get("content-type")).toBe("video/mp4");
    expect(new Uint8Array(await response.arrayBuffer())).toEqual(new Uint8Array([1, 2, 3]));
  });

  it("passes on the API's rule not to store a response, and adds no rule itself", async () => {
    // The CCTV replay can show faces and number plates, so the API sends it with no-store.
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(new Uint8Array([1]), {
        status: 206, headers: { "content-type": "video/mp4", "cache-control": "no-store" },
      }))
      .mockResolvedValueOnce(Response.json({ status: "ok" }));
    vi.stubGlobal("fetch", fetchMock);
    const path = ["video", "analyses", "run-1", "replay"];

    const replay = await GET(new NextRequest(`http://localhost/api/v1/${path.join("/")}`), context(path));
    expect(replay.headers.get("cache-control")).toBe("no-store");

    const health = await GET(new NextRequest("http://localhost/api/v1/health"), context(["health"]));
    expect(health.headers.get("cache-control")).toBeNull();
  });

  it("keeps a slow video response readable after the five-second header limit", async () => {
    let streamController!: ReadableStreamDefaultController<Uint8Array>;
    const stream = new ReadableStream<Uint8Array>({
      start(controller) {
        streamController = controller;
      },
    });
    const fetchMock = vi.fn().mockImplementation(async (_target, options: RequestInit) => {
      options.signal?.addEventListener("abort", () => streamController.error(new Error("response aborted")));
      return new Response(stream, { status: 200, headers: { "content-type": "video/mp4" } });
    });
    vi.stubGlobal("fetch", fetchMock);

    const response = await GET(new NextRequest("http://localhost/api/v1/videos/slow.mp4"), context(["videos", "slow.mp4"]));
    await new Promise((resolve) => setTimeout(resolve, 8_000));
    expect(fetchMock.mock.calls[0][1].signal.aborted).toBe(false);
    streamController.enqueue(new Uint8Array([1, 2, 3]));
    streamController.close();
    expect(new Uint8Array(await response.arrayBuffer())).toEqual(new Uint8Array([1, 2, 3]));
  }, 12_000);

  it("allows an upload more than five seconds to receive response headers", async () => {
    vi.useFakeTimers();
    try {
      let resolveFetch!: (response: Response) => void;
      const fetchMock = vi.fn().mockReturnValue(new Promise<Response>((resolve) => { resolveFetch = resolve; }));
      vi.stubGlobal("fetch", fetchMock);
      const request = new NextRequest("http://localhost/api/v1/videos", {
        method: "POST",
        body: new Uint8Array([0, 255]),
      });

      const pending = POST(request, context(["videos"]));
      await vi.advanceTimersByTimeAsync(6_000);
      expect(fetchMock).toHaveBeenCalledOnce();
      expect(fetchMock.mock.calls[0][1].signal.aborted).toBe(false);
      resolveFetch(new Response(null, { status: 204 }));
      expect((await pending).status).toBe(204);
      await vi.advanceTimersByTimeAsync(60_000);
      expect(fetchMock.mock.calls[0][1].signal.aborted).toBe(false);
    } finally {
      vi.useRealTimers();
    }
  });

  it("returns an unavailable error when a GET never receives response headers", async () => {
    vi.useFakeTimers();
    try {
      vi.stubGlobal("fetch", vi.fn().mockImplementation((_target, options: RequestInit) =>
        new Promise((_resolve, reject) => {
          options.signal?.addEventListener("abort", () => reject(new Error("timed out")));
        }),
      ));
      const pending = GET(new NextRequest("http://localhost/api/v1/health"), context(["health"]));
      await vi.advanceTimersByTimeAsync(5_000);
      const response = await pending;
      expect(response.status).toBe(502);
      await expect(response.json()).resolves.toMatchObject({ error: { code: "api_unavailable" } });
    } finally {
      vi.useRealTimers();
    }
  });

  it("allows dotted IDs and rejects traversal segments", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);
    const request = new NextRequest("http://localhost/api/v1/jobs/v1.0");

    expect((await GET(request, context(["jobs", "v1.0"]))).status).toBe(204);
    expect(fetchMock.mock.calls[0][0].pathname).toBe("/api/v1/jobs/v1.0");
    expect((await GET(request, context(["jobs", "."]))).status).toBe(400);
    expect((await GET(request, context(["jobs", ".."]))).status).toBe(400);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});
