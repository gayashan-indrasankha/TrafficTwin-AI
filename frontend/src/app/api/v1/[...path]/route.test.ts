// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

import { GET, POST } from "./route";

afterEach(() => vi.unstubAllGlobals());

const context = (path: string[]) => ({ params: Promise.resolve({ path }) });

describe("API proxy", () => {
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
