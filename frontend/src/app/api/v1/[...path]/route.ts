import type { NextRequest } from "next/server";

type RouteContext = { params: Promise<{ path: string[] }> };

async function forward(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  if (!path.length || path.some((part) => !/^[A-Za-z0-9_-]+$/.test(part))) {
    return Response.json({ error: { code: "invalid_path", message: "Invalid API path", details: {} } }, { status: 400 });
  }

  try {
    const base = process.env.API_BASE_URL || "http://127.0.0.1:8000";
    const target = new URL(`/api/v1/${path.map(encodeURIComponent).join("/")}${request.nextUrl.search}`, base);
    const upstream = await fetch(target, {
      method: request.method,
      headers: request.method === "POST" ? { "content-type": request.headers.get("content-type") ?? "application/json" } : {},
      body: request.method === "POST" ? await request.text() : undefined,
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    return new Response(upstream.body, {
      status: upstream.status,
      headers: { "content-type": upstream.headers.get("content-type") ?? "application/json" },
    });
  } catch {
    return Response.json(
      { error: { code: "api_unavailable", message: "API is unavailable", details: {} } },
      { status: 502 },
    );
  }
}

export { forward as GET, forward as POST };
