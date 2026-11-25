/**
 * Moves reviewed, complete candidates from <domain>/candidates.json into <domain>/questions.json.
 * Candidates that are not reviewed, or still have missing fields, stay where they are.
 *
 * Run with: npm run dataset:promote -- [--domain dsa] [--dry-run]
 */
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { questionSchema } from "./question-schema";

const args = process.argv.slice(2);
const domainIndex = args.indexOf("--domain");
const DOMAIN = domainIndex !== -1 ? args[domainIndex + 1] : "dsa";
const DRY_RUN = args.includes("--dry-run");

const folder = path.join(process.cwd(), "ml", "dataset", DOMAIN);
const candidatesFile = path.join(folder, "candidates.json");
const questionsFile = path.join(folder, "questions.json");

if (!existsSync(candidatesFile)) {
  console.error(`No candidates file at ${candidatesFile}.`);
  process.exit(1);
}

const candidates = JSON.parse(readFileSync(candidatesFile, "utf8")) as Record<string, unknown>[];
const questions = existsSync(questionsFile)
  ? (JSON.parse(readFileSync(questionsFile, "utf8")) as Record<string, unknown>[])
  : [];
const existingIds = new Set(questions.map((question) => question.id));

const promoted: Record<string, unknown>[] = [];
const remaining: Record<string, unknown>[] = [];
const problems: string[] = [];

for (const candidate of candidates) {
  const { review, ...question } = candidate;
  const status = (review as { status?: string } | undefined)?.status;
  if (status !== "reviewed") {
    remaining.push(candidate);
    continue;
  }

  const result = questionSchema.safeParse(question);
  if (!result.success) {
    const fields = [...new Set(result.error.issues.map((issue) => issue.path.join(".")))];
    problems.push(`${String(question.id)}: marked reviewed but invalid (${fields.join(", ")})`);
    remaining.push(candidate);
    continue;
  }
  if (existingIds.has(result.data.id)) {
    problems.push(`${result.data.id}: id already exists in questions.json`);
    remaining.push(candidate);
    continue;
  }

  existingIds.add(result.data.id);
  promoted.push(question); // keep the original key order, minus the review block
}

console.log(`Promoting ${promoted.length} of ${candidates.length} candidate(s) into ${DOMAIN}/questions.json.`);
for (const question of promoted) console.log(`  + ${String(question.id)}`);
if (problems.length > 0) {
  console.log("\nKept in candidates.json:");
  for (const problem of problems) console.log(`  - ${problem}`);
}

if (DRY_RUN) {
  console.log("\nDry run: no files changed.");
} else if (promoted.length > 0) {
  writeFileSync(questionsFile, `${JSON.stringify([...questions, ...promoted], null, 2)}\n`);
  writeFileSync(candidatesFile, `${JSON.stringify(remaining, null, 2)}\n`);
  console.log(`\nquestions.json now has ${questions.length + promoted.length} question(s). Run npm run dataset:validate to check.`);
}
