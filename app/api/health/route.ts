import { NextResponse } from "next/server";
import { prisma } from "@/lib/db/prisma";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

async function checkHttp(url: string, endpoint: string, timeout = 2500): Promise<boolean> {
  try {
    const response = await fetch(`${url.replace(/\/$/, "")}${endpoint}`, {
      method: "GET", signal: AbortSignal.timeout(timeout), cache: "no-store",
    });
    return response.ok;
  } catch { return false; }
}

export async function GET() {
  const checks: Record<string, "ok" | "unavailable" | "not_configured"> = {
    database: "unavailable", aiProvider: "unavailable", customGrader: "not_configured",
  };
  try { await prisma.$queryRaw`SELECT 1`; checks.database = "ok"; } catch (error) {
    console.error("Health check: database unavailable", error);
  }
  const selected = (process.env.AI_PROVIDER || "ollama").toLowerCase();
  if (selected === "custom" || selected === "hybrid") {
    const customUrl = process.env.CUSTOM_MODEL_URL || "http://127.0.0.1:8000";
    checks.customGrader = await checkHttp(customUrl, "/health") ? "ok" : "unavailable";
    const ollamaUrl = process.env.OLLAMA_BASE_URL || "http://localhost:11434";
    checks.aiProvider = await checkHttp(ollamaUrl, "/api/tags") ? "ok" : "unavailable";
  } else {
    const baseUrl = process.env.OLLAMA_BASE_URL || "http://localhost:11434";
    const configuredModel = process.env.OLLAMA_MODEL || "qwen2.5:3b";
    try {
      const response = await fetch(`${baseUrl}/api/tags`, { method: "GET", signal: AbortSignal.timeout(2500), cache: "no-store" });
      if (response.ok) {
        const data = await response.json() as { models?: { name?: string }[] };
        if ((data.models ?? []).some(model => model.name === configuredModel || model.name?.startsWith(`${configuredModel}:`))) checks.aiProvider = "ok";
      }
    } catch { /* compact health response */ }
  }
  const healthy = checks.database === "ok" && (selected === "ollama" ? checks.aiProvider === "ok" : checks.aiProvider === "ok" && checks.customGrader === "ok");
  return NextResponse.json({ status: healthy ? "ok" : "degraded", service: "human-ai-interview", timestamp: new Date().toISOString(), provider: selected, checks }, { status: healthy ? 200 : 503 });
}
