import { NextRequest, NextResponse } from "next/server";
import fs from "node:fs";
import path from "node:path";

function resolveServerApiSecret(): string {
  const raw = (
    process.env.API_SECRET ||
    process.env.API_SECERT ||
    process.env.BACKEND_API_SECRET ||
    process.env.X_API_SECRET ||
    ""
  ).trim();
  const fromEnv = raw.replace(/^["']|["']$/g, "").trim();
  if (fromEnv) return fromEnv;

  // Local dev convenience (server-only, never sent to client): read ../../backend/.env if not duplicated in .env.local
  try {
    const backendEnvPath = path.resolve(process.cwd(), "..", "..", "backend", ".env");
    if (fs.existsSync(backendEnvPath)) {
      const lines = fs.readFileSync(backendEnvPath, "utf-8").split(/\r?\n/);
      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed || trimmed.startsWith("#")) continue;
        const eqIdx = trimmed.indexOf("=");
        if (eqIdx === -1) continue;
        const key = trimmed.slice(0, eqIdx).trim();
        const val = trimmed.slice(eqIdx + 1).trim();
        if ((key === "API_SECRET" || key === "API_SECERT") && val) {
          return val;
        }
      }
    }
  } catch {
    // Ignore filesystem errors in serverless deployments where env vars are set directly
  }
  return "";
}

async function proxyToFastApi(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  const { path: segments } = await context.params;
  let rawBase = (
    process.env.BACKEND_URL ||
    process.env.NEXT_PUBLIC_BACKEND_URL ||
    process.env.FASTAPI_URL ||
    "http://127.0.0.1:8000"
  )
    .trim()
    .replace(/^["']|["']$/g, "")
    .replace(/\/+$/, "");
  if (rawBase && !rawBase.startsWith("http://") && !rawBase.startsWith("https://")) {
    rawBase = `https://${rawBase}`;
  }
  const backendBase = rawBase;
  const targetPath = segments.join("/");
  const search = req.nextUrl.search || "";
  const url = `${backendBase}/${targetPath}${search}`;

  const headers = new Headers();
  headers.set("Accept", "application/json");

  const secret = resolveServerApiSecret();
  if (secret) {
    headers.set("X-API-Secret", secret);
  }

  const auth = req.headers.get("authorization");
  if (auth) {
    headers.set("Authorization", auth);
  }

  const clientIp =
    req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ||
    req.headers.get("x-real-ip") ||
    "127.0.0.1";
  headers.set("X-Forwarded-For", clientIp);

  const method = req.method.toUpperCase();
  let body: string | undefined = undefined;
  if (method !== "GET" && method !== "HEAD") {
    const contentType = req.headers.get("content-type");
    if (contentType) headers.set("Content-Type", contentType);
    body = await req.text();
  }

  try {
    const upstream = await fetch(url, {
      method,
      headers,
      body,
      cache: "no-store",
    });

    const text = await upstream.text();
    if (
      upstream.status === 401 &&
      text.includes("Invalid or missing X-API-Secret header")
    ) {
      return NextResponse.json(
        {
          detail: secret
            ? `X-API-Secret mismatch: Vercel sent ${secret.length} chars, which did not match Heroku's API_SECRET / API_SECERT.`
            : "Vercel server env API_SECRET (or API_SECERT) is empty. Add it in Vercel Project Settings -> Environment Variables and redeploy.",
        },
        { status: 401 }
      );
    }

    const resHeaders = new Headers();
    resHeaders.set("Content-Type", upstream.headers.get("content-type") || "application/json");
    const retryAfter = upstream.headers.get("retry-after");
    if (retryAfter) {
      resHeaders.set("Retry-After", retryAfter);
    }

    return new NextResponse(text, {
      status: upstream.status,
      headers: resHeaders,
    });
  } catch (err) {
    const reason = err instanceof Error ? err.message : "Network error";
    return NextResponse.json(
      { detail: `QuickBasket backend unreachable at ${backendBase} (${reason}).` },
      { status: 502 }
    );
  }
}

export const GET = proxyToFastApi;
export const POST = proxyToFastApi;
export const PATCH = proxyToFastApi;
export const DELETE = proxyToFastApi;
