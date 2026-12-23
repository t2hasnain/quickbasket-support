import { NextRequest, NextResponse } from "next/server";

const PHASE2_BASE = (
  process.env.PHASE2_API_URL ||
  process.env.NEXT_PUBLIC_PHASE2_API_URL ||
  "http://127.0.0.1:8001"
).replace(/\/$/, "");

async function proxyPhase2(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  const target = `${PHASE2_BASE}/api/${path.join("/")}${req.nextUrl.search}`;

  const headers: Record<string, string> = {};
  const auth = req.headers.get("authorization");
  if (auth) headers["Authorization"] = auth;
  const ct = req.headers.get("content-type");
  if (ct) headers["Content-Type"] = ct;

  const init: RequestInit = {
    method: req.method,
    headers,
    cache: "no-store",
  };
  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = await req.text();
  }

  try {
    const upstream = await fetch(target, init);
    const text = await upstream.text();
    return new NextResponse(text, {
      status: upstream.status,
      headers: {
        "Content-Type": upstream.headers.get("content-type") || "application/json",
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "Phase 2 Customer API is unreachable. Start uvicorn copilot.api:create_app --factory --port 8001." },
      { status: 502 },
    );
  }
}

export const GET = proxyPhase2;
export const POST = proxyPhase2;
export const PATCH = proxyPhase2;
