import { AIAnswerAnalysis, InterviewContext } from "./ai-provider";
import { gradeWithDomainModel } from "./domain-grader-client";
import { getBankQuestionByText } from "./question-bank";

export async function generateAIQuestion(_context: InterviewContext) {
  throw new Error("AI text generation is disabled. Set QUESTION_SOURCE=bank to use the offline DSA question bank.");
}

export async function analyzeCandidateAnswer(
  context: InterviewContext,
  answer: string,
): Promise<AIAnswerAnalysis> {
  const question = getBankQuestionByText(context.currentQuestion || "");
  if (!question) {
    throw new Error("No matching DSA bank entry exists for this question. Use a question from the DSA bank to enable local model grading.");
  }
  return gradeWithDomainModel({
    question: question.question,
    referenceAnswer: question.reference_answer,
    keyPoints: question.key_points,
    answer,
  });
}
