import type { AIAnswerAnalysis, AIQuestion, InterviewContext } from "./ai-provider";
import { gradeWithDomainModel } from "./domain-grader-client";
import { getBankQuestionByText } from "./question-bank";

export async function generateAIQuestion(
  _context: InterviewContext,
): Promise<AIQuestion> {
  throw new Error(
    "Question generation is offline. Set QUESTION_SOURCE=bank to use the project DSA question bank.",
  );
}

export async function analyzeCandidateAnswer(
  context: InterviewContext,
  answer: string,
): Promise<AIAnswerAnalysis> {
  const question = getBankQuestionByText(context.currentQuestion || "");

  // The DSA answer grader is only applicable to questions in the technical bank.
  // The opening conversation is not a technical assessment.
  if (!question) {
    return {
      score: 5,
      strengths: [],
      weaknesses: [],
      feedback: "Introduction acknowledged. No technical score is assigned to the introduction.",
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
