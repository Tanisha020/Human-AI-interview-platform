/**
 * Imports LeetCodeDataset (newfacade/LeetCodeDataset, Apache-2.0) into our question format
 * and writes a balanced shortlist to ml/dataset/dsa/candidates.json for review.
 *
 * Run with: npm run dataset:import
 * Needs the raw files in ml/raw/ (see ml/dataset/README.md for download links).
 */
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

const ROOT = process.cwd();
const RAW_FILES = [
  "ml/raw/LeetCodeDataset-train.jsonl",
  "ml/raw/LeetCodeDataset-test.jsonl",
];
const QUESTIONS_FILE = "ml/dataset/dsa/questions.json";
const OUTPUT_FILE = "ml/dataset/dsa/candidates.json";

// Shortlist size per topic and difficulty (10 topics x 30 = 300, roughly 40/40/20).
const PER_TOPIC_QUOTA = { EASY: 12, MEDIUM: 12, HARD: 6 } as const;
const TARGET_TOTAL = 300;
const MAX_TEST_CASES = 5;
const MIN_TEST_CASES = 2;
const MAX_TEST_INPUT_CHARS = 300;
// Candidate IDs start here so they never clash with hand-written questions (001-100).
const FIRST_CANDIDATE_NUMBER = 101;

type Difficulty = "EASY" | "MEDIUM" | "HARD";

type RawRow = {
  task_id: string;
  question_id: number;
  difficulty: "Easy" | "Medium" | "Hard";
  tags: string[];
  problem_description: string;
  starter_code: string;
  completion: string;
  input_output: { input: string | null; output: string | null }[] | null;
};

// Ordered from most to least specific: the first matching rule decides the topic.
const TOPIC_RULES: { topic: string; code: string; tags: string[] }[] = [
  { topic: "dynamic-programming", code: "dp", tags: ["Dynamic Programming", "Memoization"] },
  { topic: "linked-lists", code: "ll", tags: ["Linked List"] },
  {
    topic: "trees",
    code: "tree",
    tags: ["Tree", "Binary Tree", "Binary Search Tree", "Trie", "Segment Tree", "Binary Indexed Tree"],
  },
  {
    topic: "graphs",
    code: "graph",
    tags: [
      "Graph",
      "Topological Sort",
      "Shortest Path",
      "Union Find",
      "Minimum Spanning Tree",
      "Eulerian Circuit",
      "Strongly Connected Component",
      "Biconnected Component",
    ],
  },
  { topic: "stacks-queues", code: "sq", tags: ["Stack", "Queue", "Monotonic Stack", "Monotonic Queue"] },
  { topic: "recursion", code: "rec", tags: ["Backtracking", "Recursion", "Divide and Conquer"] },
  { topic: "graphs", code: "graph", tags: ["Depth-First Search", "Breadth-First Search"] },
  {
    topic: "searching-sorting",
    code: "ss",
    tags: ["Binary Search", "Sorting", "Merge Sort", "Quickselect", "Counting Sort", "Bucket Sort", "Radix Sort"],
  },
  { topic: "hashing", code: "hash", tags: ["Hash Table", "Hash Function", "Rolling Hash", "Counting"] },
  { topic: "strings", code: "str", tags: ["String", "String Matching"] },
  { topic: "arrays", code: "arr", tags: ["Array", "Two Pointers", "Sliding Window", "Prefix Sum", "Matrix"] },
];
const SKIP_TAGS = new Set(["Concurrency", "Interactive"]);
const TOPIC_ORDER = [...new Set(TOPIC_RULES.map((rule) => rule.topic))];
const TOPIC_CODE = Object.fromEntries(TOPIC_RULES.map((rule) => [rule.topic, rule.code]));

const DIFFICULTY_MAP: Record<RawRow["difficulty"], Difficulty> = {
  Easy: "EASY",
  Medium: "MEDIUM",
  Hard: "HARD",
};

/** Converts a Python literal (True/None/'str'/tuples) into a JS value. Returns undefined if unparseable. */
function parsePythonLiteral(text: string): unknown {
  let json = "";
  let i = 0;
  while (i < text.length) {
    const char = text[i];
    if (char === "'" || char === '"') {
      let value = "";
      i++;
      while (i < text.length && text[i] !== char) {
        if (text[i] === "\\" && i + 1 < text.length) {
          const next = text[i + 1];
          value += next === "n" ? "\n" : next === "t" ? "\t" : next;
          i += 2;
        } else {
          value += text[i++];
        }
      }
      if (i >= text.length) return undefined;
      json += JSON.stringify(value);
      i++;
    } else if (/[A-Za-z_]/.test(char)) {
      let word = "";
      while (i < text.length && /\w/.test(text[i])) word += text[i++];
      const mapped: Record<string, string> = {
        True: "true",
        False: "false",
        None: "null",
        true: "true",
        false: "false",
        null: "null",
      };
      if (!(word in mapped)) return undefined;
      json += mapped[word];
    } else {
      json += char === "(" ? "[" : char === ")" ? "]" : char;
      i++;
    }
  }
  try {
    return JSON.parse(json.replace(/,\s*([\]}])/g, "$1"));
  } catch {
    return undefined;
  }
}

/** Splits "nums = [1,2], target = 3" into named arguments. */
function parseInput(input: string): Record<string, unknown> | undefined {
  const parts: string[] = [];
  let depth = 0;
  let quote: string | null = null;
  let current = "";
  for (const char of input) {
    if (quote) {
      if (char === quote) quote = null;
    } else if (char === "'" || char === '"') {
      quote = char;
    } else if ("[({".includes(char)) {
      depth++;
    } else if ("])}".includes(char)) {
      depth--;
    } else if (char === "," && depth === 0) {
      parts.push(current);
      current = "";
      continue;
    }
    current += char;
  }
  parts.push(current);

  const args: Record<string, unknown> = {};
  for (const part of parts) {
    const match = part.trim().match(/^(\w+)\s*=\s*([\s\S]+)$/);
    if (!match) return undefined;
    const value = parsePythonLiteral(match[2].trim());
    if (value === undefined) return undefined;
    args[match[1]] = value;
  }
  return Object.keys(args).length > 0 ? args : undefined;
}

/** Rejects values JSON cannot hold exactly (integers beyond 2^53, NaN/Infinity). */
function isSafeValue(value: unknown): boolean {
  if (typeof value === "number") return Number.isFinite(value) && (!Number.isInteger(value) || Number.isSafeInteger(value));
  if (Array.isArray(value)) return value.every(isSafeValue);
  if (value && typeof value === "object") return Object.values(value).every(isSafeValue);
  return true;
}

function buildTestCases(row: RawRow, signature: string) {
  // The dataset prints string return values without quotes, so take them as-is.
  const returnsString = /->\s*str$/.test(signature);
  const cases: { input: Record<string, unknown>; expected: unknown }[] = [];
  const seen = new Set<string>();
  for (const { input, output } of row.input_output ?? []) {
    if (cases.length >= MAX_TEST_CASES) break;
    if (typeof input !== "string" || typeof output !== "string") continue;
    if (input.length > MAX_TEST_INPUT_CHARS || output === "None" || output.startsWith("Error")) continue;
    if (seen.has(input)) continue;
    const args = parseInput(input);
    const expected = returnsString ? output : parsePythonLiteral(output);
    if (!args || expected === undefined || !isSafeValue(args) || !isSafeValue(expected)) continue;
    seen.add(input);
    cases.push({ input: args, expected });
  }
  return cases;
}

/** "class Solution:\n    def twoSum(self, nums: List[int]) -> List[int]:" -> "def twoSum(nums: List[int]) -> List[int]" */
function buildSignature(starterCode: string): string | undefined {
  // Ignore the commented-out TreeNode/ListNode class definitions above class Solution.
  const code = starterCode
    .split("\n")
    .filter((line) => !line.trim().startsWith("#"))
    .join("\n");
  const match = code.match(/def\s+\w+\s*\([\s\S]*?\)\s*(->\s*[^:]+)?:/);
  if (!match) return undefined;
  return match[0]
    .replace(/\(\s*self\s*,?\s*/, "(")
    .replace(/\s+/g, " ")
    .replace(/:\s*$/, "")
    .trim();
}

function chooseTopic(tags: string[]): string | undefined {
  return TOPIC_RULES.find((rule) => rule.tags.some((tag) => tags.includes(tag)))?.topic;
}

const kebab = (tag: string) =>
  tag.toLowerCase().replace(/\(.*?\)/g, "").trim().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

// ---- Protect review work: never overwrite drafted or reviewed candidates by accident ----
const outputPath = path.join(ROOT, OUTPUT_FILE);
if (existsSync(outputPath) && !process.argv.includes("--force")) {
  const current = JSON.parse(readFileSync(outputPath, "utf8")) as { review?: { status?: string } }[];
  const worked = current.filter((candidate) => candidate.review?.status && candidate.review.status !== "needs_review");
  if (worked.length > 0) {
    console.error(
      `${OUTPUT_FILE} has ${worked.length} drafted or reviewed candidate(s); re-importing would erase that work.\n` +
        "Promote reviewed ones first (npm run dataset:promote), or re-run with --force to overwrite anyway."
    );
    process.exit(1);
  }
}

// ---- Load ----
const missing = RAW_FILES.filter((file) => !existsSync(path.join(ROOT, file)));
if (missing.length > 0) {
  console.error(`Missing raw file(s): ${missing.join(", ")}\nSee ml/dataset/README.md for download links.`);
  process.exit(1);
}

const rows: RawRow[] = RAW_FILES.flatMap((file) =>
  readFileSync(path.join(ROOT, file), "utf8")
    .split("\n")
    .filter((line) => line.trim())
    .map((line) => JSON.parse(line) as RawRow)
);

// LeetCode problems already in the hand-written bank are skipped.
const existing = JSON.parse(readFileSync(path.join(ROOT, QUESTIONS_FILE), "utf8")) as { source?: string }[];
const existingLeetcodeIds = new Set(
  existing
    .map((question) => question.source?.match(/^adapted:leetcode-(\d+)$/)?.[1])
    .filter((id): id is string => Boolean(id))
    .map(Number)
);

// ---- Convert ----
const skipped = { duplicate: 0, noTopic: 0, unsupported: 0, noSignature: 0, fewTests: 0 };
const seenIds = new Set<number>();
type Converted = {
  row: RawRow;
  topic: string;
  difficulty: Difficulty;
  signature: string;
  testCases: ReturnType<typeof buildTestCases>;

};
const converted: Converted[] = [];

for (const row of rows.sort((a, b) => a.question_id - b.question_id)) {
  if (seenIds.has(row.question_id) || existingLeetcodeIds.has(row.question_id)) {
    skipped.duplicate++;
    continue;
  }
  seenIds.add(row.question_id);
  if (row.tags.some((tag) => SKIP_TAGS.has(tag))) {
    skipped.unsupported++;
    continue;
  }
  const topic = chooseTopic(row.tags);
  if (!topic) {
    skipped.noTopic++;
    continue;
  }
  const signature = buildSignature(row.starter_code);
  if (!signature) {
    skipped.noSignature++;
    continue;
  }
  const testCases = buildTestCases(row, signature);
  if (testCases.length < MIN_TEST_CASES) {
    skipped.fewTests++;
    continue;
  }
  converted.push({ row, topic, difficulty: DIFFICULTY_MAP[row.difficulty], signature, testCases });
}

// ---- Shortlist: per-topic quota first, then top up to TARGET_TOTAL keeping ~40/40/20 ----
// Lower LeetCode numbers come first: they are the older, more classic interview problems.
const picked = new Set<Converted>();
for (const topic of TOPIC_ORDER) {
  for (const difficulty of ["EASY", "MEDIUM", "HARD"] as const) {
    converted
      .filter((item) => item.topic === topic && item.difficulty === difficulty)
      .slice(0, PER_TOPIC_QUOTA[difficulty])
      .forEach((item) => picked.add(item));
  }
}
const overallQuota = { EASY: TARGET_TOTAL * 0.4, MEDIUM: TARGET_TOTAL * 0.4, HARD: TARGET_TOTAL * 0.2 };
for (const difficulty of ["EASY", "MEDIUM", "HARD"] as const) {
  for (const item of converted) {
    if (picked.size >= TARGET_TOTAL) break;
    const have = [...picked].filter((p) => p.difficulty === difficulty).length;
    if (have >= overallQuota[difficulty]) break;
    if (item.difficulty === difficulty && !picked.has(item)) picked.add(item);
  }
}

// ---- Write candidates ----
const nextNumber: Record<string, number> = {};
const candidates = [...picked]
  .sort(
    (a, b) =>
      TOPIC_ORDER.indexOf(a.topic) - TOPIC_ORDER.indexOf(b.topic) ||
      a.row.question_id - b.row.question_id
  )
  .map(({ row, topic, difficulty, signature, testCases }) => {
    const code = TOPIC_CODE[topic];
    nextNumber[code] = nextNumber[code] ?? FIRST_CANDIDATE_NUMBER;
    const number = String(nextNumber[code]++).padStart(3, "0");
    return {
      id: `dsa-${code}-${number}`,
      domain: "dsa",
      topic,
      difficulty,
      type: "CODING",
      question: row.problem_description.trim(),
      reference_answer: "",
      key_points: [] as string[],
      time_complexity: "",
      space_complexity: "",
      follow_ups: [] as string[],
      function_signature: signature,
      test_cases: testCases,
      tags: row.tags.map(kebab),
      source: `adapted:leetcode-${row.question_id}`,
      review: {
        status: "needs_review",
        original_title: row.task_id,
        solution_code: row.completion.trim(),
        todo: [
          "Rewrite question in our own words",
          "Write reference_answer (explanation, not only code)",
          "Add at least 2 key_points",
          "Fill time_complexity and space_complexity",
          "Add follow_ups",
          "Check difficulty label and test cases, then set status to reviewed",
        ],
      },
    };
  });

writeFileSync(path.join(ROOT, OUTPUT_FILE), `${JSON.stringify(candidates, null, 2)}\n`);

// ---- Summary ----
const count = (key: (c: (typeof candidates)[number]) => string) =>
  candidates.reduce<Record<string, number>>((acc, c) => ((acc[key(c)] = (acc[key(c)] ?? 0) + 1), acc), {});

console.log(`Read ${rows.length} rows, ${converted.length} usable after conversion.`);
console.log(
  `Skipped: ${skipped.duplicate} duplicate/already in bank, ${skipped.unsupported} unsupported, ` +
    `${skipped.noTopic} no DSA topic, ${skipped.noSignature} no signature, ${skipped.fewTests} < ${MIN_TEST_CASES} usable tests.`
);
console.log(`\nWrote ${candidates.length} candidates to ${OUTPUT_FILE}`);
console.log("By difficulty:", count((c) => c.difficulty));
console.log("By topic:", count((c) => c.topic));
