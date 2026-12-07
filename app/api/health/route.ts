import { NextResponse } from "next/server";
import { prisma } from "@/lib/db/prisma";

export async function GET() {
  let database: "ok" | "unavailable" = "unavailable";
  let customModel: "ok" | "unavailable" = "unavailable";

  try {
    await prisma.$queryRaw`SELECT 1`;
    database = "ok";
  } catch (error) {
    console.error("Health check: database unavailable", error);
  }

  try {
    const base = process.env.CUSTOM_MODEL_URL || "http://127.0.0.1:8000";
    const response = await fetch(`${base.replace(/\/$/, "")}/health`, {
      signal: AbortSignal.timeout(3000),
      cache: "no-store",
    });
    if (response.ok) {
      const payload = await response.json() as { status?: string; model_loaded?: boolean };
      if (payload.status === "ready" && payload.model_loaded === true) {
        customModel = "ok";
      }
    }
  } catch {
    // The response below reports a degraded status without exposing internals.
  }

  const status = database === "ok" && customModel === "ok" ? "ok" : "degraded";
  return NextResponse.json(
    {
      status,
      service: "human-ai-interview",
      provider: "project-trained-distilroberta-grader",
      checks: { database, customModel },
      timestamp: new Date().toISOString(),
    },
    { status: status === "ok" ? 200 : 503 },
  );
}
