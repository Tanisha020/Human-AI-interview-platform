import assert from "node:assert/strict";
import test from "node:test";

import { analyzeCandidateAnswer } from "../server/ai/ai-service";

const openingQuestion =
  "Hello, welcome to your interview. To begin, could you briefly introduce yourself and walk me through your background?";

test("opening introduction uses the behavioral rubric and rewards a complete introduction", async () => {
  const answer = `Good morning, my name is Tanisha. I’m currently in my final year of B.Tech in Information Technology at NIT Kurukshetra. Over the past year, I’ve had the opportunity to work at Google, where I worked on improving the verification of user-generated Google Maps information, and at D. E. Shaw, where I worked on building the frontend of an investment strategy simulator. These experiences gave me a good mix of problem-solving and practical engineering experience. I really enjoy understanding how things work and finding practical solutions to challenging problems. Outside academics, I enjoy photography, which is something I do as a creative outlet.`;

  const result = await analyzeCandidateAnswer(
    {
      jobTitle: "Software Engineer",
      jobDescription: "Software engineering role",
      difficulty: "MEDIUM",
      questionNumber: 1,
      currentQuestion: openingQuestion,
      conversation: [],
    },
    answer,
  );

  assert.ok(result.score >= 9, `Expected a strong introduction score, received ${result.score}`);
  assert.ok((result.behavioral ?? 0) >= 9);
  assert.ok((result.communication ?? 0) >= 9);
  assert.equal(result.shouldFollowUp, false);
  assert.equal(result.weaknesses.length, 0);
  assert.match(result.feedback, /communication and behavioral rubric/i);
});

test("opening introduction is detected by its question text even if question number changes", async () => {
  const result = await analyzeCandidateAnswer(
    {
      questionNumber: 2,
      currentQuestion: openingQuestion,
      conversation: [],
    },
    "I am a student and I enjoy learning.",
  );

  assert.match(result.feedback, /communication and behavioral rubric/i);
});


test("a first-position DSA question is never mistaken for an introduction", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => new Response(JSON.stringify({
    score_0_10: 8,
    strengths: ["Uses the expected algorithm"],
    weaknesses: ["Could mention an edge case"],
    feedback: "Rubric-based score: 8/10.",
    model: "deterministic-rubric-matcher",
  }), { status: 200, headers: { "Content-Type": "application/json" } });
  try {
    const result = await analyzeCandidateAnswer(
      {
        questionNumber: 1,
        currentQuestion: "Write a function that reverses an array in place without using a built-in reverse function.",
        conversation: [],
      },
      "Use left and right pointers, swap the values, move both pointers inward. O(n) time and O(1) space.",
    );
    assert.equal(result.score, 8);
    assert.match(result.feedback, /rubric-based/i);
    assert.doesNotMatch(result.feedback, /introduction/i);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
