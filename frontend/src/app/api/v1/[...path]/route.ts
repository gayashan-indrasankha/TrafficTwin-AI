import type { NextRequest } from "next/server";

type RouteContext = { params: Promise<{ path: string[] }> };

// Cap the entire POST, including multipart framing. Never trust Content-Length alone.
const maxBodyBytes = 200_000_000;

async function readPost(request: NextRequest) {
  if (Number(request.headers.get("content-length")) > maxBodyBytes) return null;
  const reader = request.body?.getReader();
  if (!reader) return new ArrayBuffer(0);
  const chunks: Uint8Array[] = [];
  let size = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > maxBodyBytes) {
        void reader.cancel().catch(() => {});
        return null;
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const bytes = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return bytes.buffer;
}

async function forward(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  if (!path.length || path.some((part) => part === "." || part === ".." || !/^[A-Za-z0-9_.-]+$/.test(part))) {
    return Response.json({ error: { code: "invalid_path", message: "Invalid API path", details: {} } }, { status: 400 });
  }

  try {
    const base = process.env.API_BASE_URL || "http://127.0.0.1:8000";
    const target = new URL(`/api/v1/${path.map(encodeURIComponent).join("/")}${request.nextUrl.search}`, base);
    const headers = new Headers();
    const contentType = request.headers.get("content-type");
    const range = request.headers.get("range");
    if (request.method === "POST" && contentType) headers.set("content-type", contentType);
    if (range) headers.set("range", range);

    const body = request.method === "POST" ? await readPost(request) : undefined;
    if (body === null) {
      return Response.json(
        { error: { code: "payload_too_large", message: "Request exceeds 200 MB.", details: {} } },
        { status: 413 },
      );
    }
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), request.method === "POST" ? 60_000 : 5_000);
    let upstream: Response;
    try {
      upstream = await fetch(target, {
        method: request.method,
        headers,
        body,
        cache: "no-store",
        signal: controller.signal,
      });
    } finally {
      clearTimeout(timeout);
    }
    const responseHeaders = new Headers();
    for (const name of ["content-type", "content-range", "accept-ranges", "content-length", "cache-control", "x-data-label"]) {
      const value = upstream.headers.get(name);
      if (value) responseHeaders.set(name, value);
    }
    return new Response(upstream.body, {
      status: upstream.status,
      headers: responseHeaders,
    });
  } catch {
    return Response.json(
      { error: { code: "api_unavailable", message: "API is unavailable", details: {} } },
      { status: 502 },
    );
  }
}

export { forward as GET, forward as POST };
