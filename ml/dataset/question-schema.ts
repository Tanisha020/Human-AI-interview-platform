/** Shared question format used by validate.ts and promote-candidates.ts. */
import { z } from "zod";

// Allowed topics per domain. Add a new domain here when adding a new tech stack.
export const DOMAIN_TOPICS: Record<string, readonly string[]> = {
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
export const DIFFICULTIES = ["EASY", "MEDIUM", "HARD"] as const;
export const QUESTION_TYPES = ["CONCEPTUAL", "CODING"] as const;

const nonEmpty = z.string().trim().min(1);

const testCaseSchema = z.object({
  input: z.record(z.string(), z.unknown()),
  expected: z.unknown().refine((value) => value !== undefined, {
    message: "expected is required",
  }),
});

export const questionSchema = z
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

export type Question = z.infer<typeof questionSchema>;
