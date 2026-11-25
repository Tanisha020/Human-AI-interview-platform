/**
 * Validates every ml/dataset/<domain>/questions.json file.
 * Run with: npm run dataset:validate
 */
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { z } from "zod";

// Allowed topics per domain. Add a new domain here when adding a new tech stack.
const DOMAIN_TOPICS: Record<string, readonly string[]> = {
  dsa: [
    "arrays",
    "strings",
    "linked-lists",
    "stacks-queues",
    "hashing",
    "searching-sorting",
    "recursion",
    "trees",
    "graphs",
    "dynamic-programming",
  ],
};

// Same values as InterviewDifficulty in prisma/schema.prisma.
const DIFFICULTIES = ["EASY", "MEDIUM", "HARD"] as const;
const QUESTION_TYPES = ["CONCEPTUAL", "CODING"] as const;

const nonEmpty = z.string().trim().min(1);

const testCaseSchema = z.object({
  input: z.record(z.string(), z.unknown()),
  expected: z.unknown().refine((value) => value !== undefined, {
    message: "expected is required",
  }),
});

const questionSchema = z
  .object({
    id: z
      .string()
      .regex(/^[a-z]+-[a-z]+-\d{3}$/, "id must look like <domain>-<topic-code>-<3 digits>"),
    domain: nonEmpty,
    topic: nonEmpty,
    difficulty: z.enum(DIFFICULTIES),
    type: z.enum(QUESTION_TYPES),
    question: nonEmpty,
    reference_answer: nonEmpty,
    key_points: z.array(nonEmpty).min(2, "at least 2 key points are required"),
    time_complexity: nonEmpty,
    space_complexity: nonEmpty,
    follow_ups: z.array(nonEmpty),
    function_signature: nonEmpty.optional(),
    test_cases: z.array(testCaseSchema).optional(),
    tags: z.array(nonEmpty).optional(),
    source: nonEmpty.optional(),
  })
  .strict()
  .superRefine((question, ctx) => {
    if (question.type === "CODING") {
      if (!question.function_signature) {
        ctx.addIssue({
          code: "custom",
          path: ["function_signature"],
          message: "coding questions need a function_signature",
        });
      }
      if (!question.test_cases || question.test_cases.length < 2) {
        ctx.addIssue({
          code: "custom",
          path: ["test_cases"],
          message: "coding questions need at least 2 test cases",
        });
      }
    }
  });

type Question = z.infer<typeof questionSchema>;

const datasetRoot = path.join(process.cwd(), "ml", "dataset");
const errors: string[] = [];
const allQuestions: Question[] = [];

const domainFolders = readdirSync(datasetRoot, { withFileTypes: true })
  .filter((entry) => entry.isDirectory())
  .map((entry) => entry.name)
  .filter((name) => existsSync(path.join(datasetRoot, name, "questions.json")));

if (domainFolders.length === 0) {
  errors.push(`No <domain>/questions.json files found in ${datasetRoot}`);
}

for (const domain of domainFolders) {
  const file = path.join("ml", "dataset", domain, "questions.json");
  let raw: unknown;

  try {
    raw = JSON.parse(readFileSync(path.join(process.cwd(), file), "utf8"));
  } catch (error) {
    errors.push(`${file}: invalid JSON (${(error as Error).message})`);
    continue;
  }

  if (!Array.isArray(raw)) {
    errors.push(`${file}: top level must be an array of questions`);
    continue;
  }

  const allowedTopics = DOMAIN_TOPICS[domain];
  if (!allowedTopics) {
    errors.push(`${file}: domain "${domain}" has no topics in DOMAIN_TOPICS (validate.ts)`);
  }

  raw.forEach((item, index) => {
    const label = `${file} [${index}]${
      typeof item === "object" && item && "id" in item ? ` ${String(item.id)}` : ""
    }`;
    const result = questionSchema.safeParse(item);

    if (!result.success) {
      for (const issue of result.error.issues) {
        errors.push(`${label}: ${issue.path.join(".") || "(root)"} - ${issue.message}`);
      }
      return;
    }

    const question = result.data;

    if (question.domain !== domain) {
      errors.push(`${label}: domain "${question.domain}" does not match folder "${domain}"`);
    }
    if (!question.id.startsWith(`${domain}-`)) {
      errors.push(`${label}: id must start with "${domain}-"`);
    }
    if (allowedTopics && !allowedTopics.includes(question.topic)) {
      errors.push(
        `${label}: topic "${question.topic}" is not one of: ${allowedTopics.join(", ")}`
      );
    }

    allQuestions.push(question);
  });
}

const seenIds = new Map<string, number>();
for (const question of allQuestions) {
  seenIds.set(question.id, (seenIds.get(question.id) ?? 0) + 1);
}
for (const [id, count] of seenIds) {
  if (count > 1) errors.push(`Duplicate id "${id}" appears ${count} times`);
}

function countBy(key: (question: Question) => string) {
  const counts: Record<string, number> = {};
  for (const question of allQuestions) {
    const value = key(question);
    counts[value] = (counts[value] ?? 0) + 1;
  }
  return counts;
}

function printCounts(title: string, counts: Record<string, number>) {
  console.log(`\n${title}`);
  for (const [name, count] of Object.entries(counts).sort()) {
    const percent = ((count / allQuestions.length) * 100).toFixed(0);
    console.log(`  ${name.padEnd(26)} ${String(count).padStart(4)}  (${percent}%)`);
  }
}

console.log(`Checked ${allQuestions.length} valid question(s) in ${domainFolders.length} domain(s).`);

if (allQuestions.length > 0) {
  printCounts("By domain", countBy((q) => q.domain));
  printCounts("By difficulty", countBy((q) => q.difficulty));
  printCounts("By type", countBy((q) => q.type));
  printCounts("By topic", countBy((q) => `${q.domain}/${q.topic}`));
}

if (errors.length > 0) {
  console.error(`\n${errors.length} problem(s) found:`);
  for (const error of errors) console.error(`  - ${error}`);
  process.exit(1);
}

console.log("\nDataset is valid.");
