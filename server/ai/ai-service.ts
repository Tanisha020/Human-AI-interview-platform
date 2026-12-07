import type { AIAnswerAnalysis, AIQuestion, InterviewContext } from "./ai-provider";
import { gradeWithDomainModel } from "./domain-grader-client";
import { getBankQuestionByText } from "./question-bank";

export async function generateAIQuestion(
  _context: InterviewContext,
): Promise<AIQuestion> {
  throw new Error(
    "Text generation is disabled. Set QUESTION_SOURCE=bank to use the offline DSA question bank.",
  );
}

export async function analyzeCandidateAnswer(
  context: InterviewContext,
  answer: string,
): Promise<AIAnswerAnalysis> {
  const question = getBankQuestionByText(context.currentQuestion || "");

  // The opening introduction is conversational and is intentionally not
  // scored by the DSA-specific model. Technical questions use the trained model.
  if (!question) {
    return {
      score: 5,
      strengths: [],
      weaknesses: [],
      feedback:
        "Introduction acknowledged. The DSA-domain grader is used for technical question answers.",
      shouldFollowUp: false,
    };
  }

  return gradeWithDomainModel({
    question: question.question,
    referenceAnswer: question.reference_answer,
    keyPoints: question.key_points,
    answer,
  });
}
