import type { AIAnswerAnalysis } from "./ai-provider";

type ResponseShape = {
  score?: number;
  score_0_10?: number;
  strengths?: string[];
  weaknesses?: string[];
  feedback?: string;
  shouldFollowUp?: boolean;
  followUpQuestion?: string;
};

function clamp(value: unknown, fallback: number): number {
  const numeric = Number(value);
  return Number.isFinite(numeric)
    ? Math.max(0, Math.min(10, numeric))
    : fallback;
}

export async function gradeWithCustomModel(input: {
  question: string;
  referenceAnswer?: string;
  answer: string;
  keyPoints?: string[];
}): Promise<AIAnswerAnalysis> {
  const base = process.env.CUSTOM_MODEL_URL || "http://127.0.0.1:8000";
  const response = await fetch(`${base.replace(/\/$/, "")}/grade`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question: input.question,
      reference_answer: input.referenceAnswer ?? "",
      answer: input.answer,
      key_points: input.keyPoints ?? [],
    }),
    signal: AbortSignal.timeout(Number(process.env.CUSTOM_MODEL_TIMEOUT_MS || 20000)),
  });

  if (!response.ok) {
    throw new Error(
      `Custom grader request failed: ${response.status} ${(await response.text()).slice(0, 300)}`,
    );
  }

  const data = await response.json() as ResponseShape;
  const score = clamp(data.score_0_10 ?? data.score, 0);

  return {
    score,
    technicalKnowledge: score,
    strengths: Array.isArray(data.strengths) ? data.strengths : [],
    weaknesses: Array.isArray(data.weaknesses) ? data.weaknesses : [],
    feedback: data.feedback || "Score predicted by the project's fine-tuned answer-grading model.",
    shouldFollowUp: Boolean(data.shouldFollowUp && data.followUpQuestion),
    followUpQuestion: data.followUpQuestion || undefined,
  };
}
