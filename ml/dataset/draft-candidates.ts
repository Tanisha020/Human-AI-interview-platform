/**
 * Uses a local Ollama model to draft the missing fields of imported candidates
 * (rewritten question, reference answer, key points, complexities, follow-ups).
 * Drafts are marked review.status = "drafted": a person must still check each one
 * and set it to "reviewed" before it can be promoted into questions.json.
 *
 * Run with: npm run dataset:draft -- [--limit 10] [--id dsa-dp-101] [--redraft] [--model qwen2.5:3b]
 */
import dotenv from "dotenv";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { z } from "zod";

dotenv.config({ path: ".env.local", quiet: true });
dotenv.config({ path: ".env", quiet: true });

const args = process.argv.slice(2);
function option(name: string): string | undefined {
  const index = args.indexOf(`--${name}`);
  return index !== -1 ? args[index + 1] : undefined;
}

const DOMAIN = option("domain") ?? "dsa";
const LIMIT = Number(option("limit") ?? 10);
const ONLY_ID = option("id");
const REDRAFT = args.includes("--redraft");
const OLLAMA_BASE_URL = process.env.OLLAMA_BASE_URL || "http://localhost:11434";
const MODEL = option("model") ?? process.env.OLLAMA_MODEL ?? "qwen2.5:3b";
const TIMEOUT_MS = 180_000;
const MAX_ATTEMPTS = 2;

const FILE = path.join(process.cwd(), "ml", "dataset", DOMAIN, "candidates.json");

const draftSchema = z.object({
  question: z.string().trim().min(20),
  reference_answer: z.string().trim().min(40),
  key_points: z.array(z.string().trim().min(3)).min(3).max(6),
  time_complexity: z.string().trim().min(3).max(40),
  space_complexity: z.string().trim().min(3).max(40),
  follow_ups: z.array(z.string().trim().min(10)).min(1).max(3),
});
type Draft = z.infer<typeof draftSchema>;

type Candidate = {
  id: string;
  difficulty: string;
  topic: string;
  question: string;
  function_signature?: string;
  reference_answer: string;
  key_points: string[];
  time_complexity: string;
  space_complexity: string;
  follow_ups: string[];
  review: {
    status: string;
    original_title?: string;
    original_question?: string;
    solution_code?: string;
    drafted_by?: string;
    drafted_at?: string;
    [key: string]: unknown;
  };
  [key: string]: unknown;
};

function buildPrompt(candidate: Candidate): string {
  const originalQuestion = candidate.review.original_question ?? candidate.question;
  return `You are helping build a DSA interview question bank. Fill in the fields for this problem.

Problem title: ${candidate.review.original_title ?? "unknown"}
Topic: ${candidate.topic}
Difficulty: ${candidate.difficulty}
Function signature: ${candidate.function_signature ?? "n/a"}

Original problem statement:
"""
${originalQuestion.slice(0, 2500)}
"""

Reference solution (Python):
"""
${(candidate.review.solution_code ?? "").slice(0, 2500)}
"""

Return ONLY a JSON object with exactly these keys:
{
  "question": "The problem rewritten in your own words, as an interviewer would ask it out loud. Keep the same task and constraints, but do not copy sentences from the original. 2-4 sentences, no examples.",
  "reference_answer": "How a strong candidate would explain the optimal approach in words: the key idea, the main steps, important edge cases, and the complexity. 4-7 sentences. Do not include code.",
  "key_points": ["3 to 5 short, separate, checkable ideas a good answer must mention, e.g. 'Uses a hash map from value to index'"],
  "time_complexity": "Big-O time of the reference solution, e.g. O(n log n)",
  "space_complexity": "Big-O extra space, e.g. O(1)",
  "follow_ups": ["1 to 2 follow-up questions an interviewer could ask next"]
}`;
}

async function callOllama(prompt: string): Promise<string> {
  const response = await fetch(`${OLLAMA_BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      model: MODEL,
      messages: [{ role: "user", content: prompt }],
      stream: false,
      format: "json",
      keep_alive: "10m",
      options: { temperature: 0.3, num_predict: 1200 },
    }),
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!response.ok) {
    throw new Error(`Ollama request failed: ${response.status} ${await response.text()}`);
  }
  const data = (await response.json()) as { message?: { content?: string } };
  const content = data.message?.content ?? "";
  if (!content.trim()) throw new Error("Ollama returned an empty response");
  return content;
}

async function draft(candidate: Candidate): Promise<Draft> {
  let lastError = "";
  for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
    try {
      const parsed = draftSchema.safeParse(JSON.parse(await callOllama(buildPrompt(candidate))));
      if (parsed.success) return parsed.data;
      lastError = parsed.error.issues
        .map((issue) => `${issue.path.join(".")}: ${issue.message}`)
        .join("; ");
    } catch (error) {
      lastError = (error as Error).message;
    }
  }
  throw new Error(lastError);
}

async function checkOllama() {
  try {
    const response = await fetch(`${OLLAMA_BASE_URL}/api/tags`, { signal: AbortSignal.timeout(5000) });
    const data = (await response.json()) as { models?: { name: string }[] };
    const names = (data.models ?? []).map((model) => model.name);
    if (!names.some((name) => name === MODEL || name === `${MODEL}:latest`)) {
      console.error(`Model "${MODEL}" is not pulled in Ollama. Run: ollama pull ${MODEL}`);
      process.exit(1);
    }
  } catch {
    console.error(
      `Cannot reach Ollama at ${OLLAMA_BASE_URL}. Start it (ollama serve, or docker compose up -d ollama) and try again.`
    );
    process.exit(1);
  }
}

async function main() {
  if (!existsSync(FILE)) {
    console.error(`No candidates file at ${FILE}. Run npm run dataset:import first.`);
    process.exit(1);
  }
  const candidates = JSON.parse(readFileSync(FILE, "utf8")) as Candidate[];
  const save = () => writeFileSync(FILE, `${JSON.stringify(candidates, null, 2)}\n`);

  const queue = candidates
    .filter((candidate) => (ONLY_ID ? candidate.id === ONLY_ID : true))
    .filter((candidate) =>
      ONLY_ID || REDRAFT ? candidate.review.status !== "reviewed" : candidate.review.status === "needs_review"
    )
    .slice(0, ONLY_ID ? 1 : LIMIT);

  if (queue.length === 0) {
    console.log(
      ONLY_ID ? `No draftable candidate with id ${ONLY_ID} (reviewed ones are never redrafted).` : "Nothing to draft."
    );
    return;
  }

  await checkOllama();
  console.log(`Drafting ${queue.length} candidate(s) with ${MODEL}...`);

  let drafted = 0;
  const failed: string[] = [];
  for (const [index, candidate] of queue.entries()) {
    const started = Date.now();
    process.stdout.write(`  [${index + 1}/${queue.length}] ${candidate.id} ... `);
    try {
      const result = await draft(candidate);
      // Keep the original statement so the reviewer can compare it with the rewrite.
      candidate.review.original_question ??= candidate.question;
      Object.assign(candidate, result);
      candidate.review.status = "drafted";
      candidate.review.drafted_by = `ollama:${MODEL}`;
      candidate.review.drafted_at = new Date().toISOString();
      save(); // save after each one so an interrupted run keeps its progress
      drafted++;
      console.log(`done (${((Date.now() - started) / 1000).toFixed(0)}s)`);
    } catch (error) {
      failed.push(candidate.id);
      console.log(`failed: ${(error as Error).message.slice(0, 200)}`);
    }
  }

  console.log(`\nDrafted ${drafted}, failed ${failed.length}.`);
  if (failed.length > 0) console.log(`Failed ids (re-run to retry): ${failed.join(", ")}`);
  console.log(
    'Next: check each drafted candidate in candidates.json, fix it, and set review.status to "reviewed".'
  );
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
