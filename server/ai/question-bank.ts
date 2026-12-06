import fs from "node:fs";
import path from "node:path";

export type BankDifficulty = "EASY" | "MEDIUM" | "HARD";
export type BankQuestion = {
  id: string;
  domain: string;
  topic: string;
  difficulty: BankDifficulty;
  type: "CONCEPTUAL" | "CODING";
  question: string;
  reference_answer: string;
  key_points: string[];
  time_complexity: string;
  space_complexity: string;
  follow_ups: string[];
  function_signature?: string;
  test_cases?: { input: Record<string, unknown>; expected: unknown }[];
  tags?: string[];
  source?: string;
};

export type QuestionSelection = {
  question: BankQuestion;
  nextDifficulty: BankDifficulty;
  reason: string;
};

const DEFAULT_BANK_PATH = path.join(
  process.cwd(),
  "ml",
  "dataset",
  "dsa",
  "questions.json",
);

let cachedQuestions: BankQuestion[] | null = null;
let cachedMtime = 0;

export function loadQuestionBank(filePath = DEFAULT_BANK_PATH): BankQuestion[] {
  const stat = fs.statSync(filePath);
  if (cachedQuestions && cachedMtime === stat.mtimeMs && filePath === DEFAULT_BANK_PATH) {
    return cachedQuestions;
  }

  const parsed: unknown = JSON.parse(fs.readFileSync(filePath, "utf8"));
  if (!Array.isArray(parsed)) throw new Error("Question bank must contain a JSON array.");

  const questions = parsed as BankQuestion[];
  const ids = new Set<string>();
  for (const question of questions) {
    if (
      !question.id ||
      !question.question?.trim() ||
      !["EASY", "MEDIUM", "HARD"].includes(question.difficulty) ||
      !question.topic ||
      ids.has(question.id)
    ) {
      throw new Error(`Invalid or duplicate question in bank: ${question.id || "unknown"}`);
    }
    ids.add(question.id);
  }

  if (filePath === DEFAULT_BANK_PATH) {
    cachedQuestions = questions;
    cachedMtime = stat.mtimeMs;
  }
  return questions;
}

export function chooseNextDifficulty(
  configured: BankDifficulty,
  recentScores: number[],
): { difficulty: BankDifficulty; reason: string } {
  const recent = recentScores.slice(-2).filter(Number.isFinite);
  if (recent.length < 2) {
    return { difficulty: configured, reason: "Starting at the interview's configured difficulty." };
  }

  const average = recent.reduce((sum, score) => sum + score, 0) / recent.length;
  const levels: BankDifficulty[] = ["EASY", "MEDIUM", "HARD"];
  const currentIndex = levels.indexOf(configured);

  if (average >= 8 && currentIndex < 2) {
    return { difficulty: levels[currentIndex + 1], reason: "Recent answers were strong; increasing difficulty." };
  }
  if (average < 5 && currentIndex > 0) {
    return { difficulty: levels[currentIndex - 1], reason: "Recent answers need reinforcement; reducing difficulty." };
  }
  return { difficulty: configured, reason: "Maintaining difficulty based on recent performance." };
}

export function selectNextQuestion(options: {
  questions?: BankQuestion[];
  configuredDifficulty: BankDifficulty;
  recentScores?: number[];
  topic?: string;
  excludedQuestionIds?: string[];
  preferredType?: "CONCEPTUAL" | "CODING";
}): QuestionSelection | null {
  const questions = options.questions ?? loadQuestionBank();
  const decision = chooseNextDifficulty(
    options.configuredDifficulty,
    options.recentScores ?? [],
  );
  const excluded = new Set(options.excludedQuestionIds ?? []);
  const available = questions.filter((question) =>
    question.domain === "dsa" &&
    question.difficulty === decision.difficulty &&
    (!options.topic || question.topic === options.topic) &&
    (!options.preferredType || question.type === options.preferredType) &&
    !excluded.has(question.id),
  );

  if (!available.length) return null;

  // Stable sorting makes a selection repeatable for a given excluded set.
  const selected = [...available].sort((a, b) => a.id.localeCompare(b.id))[0];
  return {
    question: selected,
    nextDifficulty: decision.difficulty,
    reason: decision.reason,
  };
}

export function resetQuestionBankCache(): void {
  cachedQuestions = null;
  cachedMtime = 0;
}
