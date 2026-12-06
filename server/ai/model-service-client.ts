import type { AIAnswerAnalysis } from "./ai-provider";

type ModelServiceResponse = {
  score?: number;
  score_0_10?: number;
  strengths?: string[];
  weaknesses?: string[];
  feedback?: string;
  shouldFollowUp?: boolean;
  followUpQuestion?: string;
  dimensions?: Record<string, number>;
  technicalKnowledge?: number;
  problemSolving?: number;
  communication?: number;
  relevance?: number;
  confidence?: number;
  behavioral?: number;
  jobSkills?: number;
};

function clamp(value: unknown, fallback: number): number {
  const number = Number(value);
  if (!Number.isFinite(number)) return fallback;
  return Math.max(0, Math.min(10, number));
}

export async function gradeWithCustomModel(input: {
  question: string;
  referenceAnswer?: string;
  answer: string;
  keyPoints?: string[];
}): Promise<AIAnswerAnalysis> {
  const baseUrl = process.env.CUSTOM_MODEL_URL || "http://127.0.0.1:8000";
  const response = await fetch(`${baseUrl.replace(/\/$/, "")}/grade`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
    signal: AbortSignal.timeout(Number(process.env.CUSTOM_MODEL_TIMEOUT_MS || 20000)),
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`Custom grader request failed: ${response.status} ${detail.slice(0, 300)}`);
  }

  const result = (await response.json()) as ModelServiceResponse;
  const rawScore = result.score_0_10 ?? result.score;
  const score = clamp(rawScore, 0);
  const dimensions = result.dimensions ?? {};

  return {
    score,
    strengths: Array.isArray(result.strengths) ? result.strengths : [],
    weaknesses: Array.isArray(result.weaknesses) ? result.weaknesses : [],
    feedback: result.feedback || "Answer scored by the custom answer-grading model.",
    technicalKnowledge: clamp(result.technicalKnowledge ?? dimensions.technicalKnowledge, score),
    problemSolving: clamp(result.problemSolving ?? dimensions.problemSolving, score),
    communication: clamp(result.communication ?? dimensions.communication, score),
    relevance: clamp(result.relevance ?? dimensions.relevance, score),
    confidence: clamp(result.confidence ?? dimensions.confidence, score),
    behavioral: clamp(result.behavioral ?? dimensions.behavioral, score),
    jobSkills: clamp(result.jobSkills ?? dimensions.jobSkills, score),
    shouldFollowUp: Boolean(result.shouldFollowUp && result.followUpQuestion),
    followUpQuestion: result.followUpQuestion || undefined,
  };
}
