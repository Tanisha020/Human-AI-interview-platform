import { NextResponse } from "next/server";
import { prisma } from "@/lib/db/prisma";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET() {
  let database: "ok" | "unavailable" = "unavailable";
  let grader: "ok" | "unavailable" = "unavailable";
  try { await prisma.$queryRaw`SELECT 1`; database = "ok"; } catch (error) {
    console.error("Health check: database unavailable", error);
  }
  try {
    const base = process.env.DOMAIN_GRADER_URL || "http://127.0.0.1:8001";
    const response = await fetch(`${base.replace(/\/$/, "")}/health`, {
      signal: AbortSignal.timeout(2000), cache: "no-store",
    });
    if (response.ok) grader = "ok";
  } catch { /* compact health response */ }
  const status = database === "ok" && grader === "ok" ? "ok" : "degraded";
  return NextResponse.json({
    status,
    service: "human-ai-interview",
    provider: "local-dsa-domain-model",
    checks: { database, domainGrader: grader },
    timestamp: new Date().toISOString(),
  }, { status: status === "ok" ? 200 : 503 });
}
