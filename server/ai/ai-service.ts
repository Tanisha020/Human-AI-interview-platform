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

function evaluateIntroduction(answer: string): AIAnswerAnalysis {
  const text = answer.trim();
  const lower = text.toLowerCase();
  const words = text.split(/\s+/).filter(Boolean);
  const hasEducation = /\b(university|college|b\.tech|btech|degree|final year|student|graduate|studying)\b/.test(lower);
  const hasExperience = /\b(internship|intern|worked|experience|company|google|project|built|developed|contributed)\b/.test(lower);
  const hasSkills = /\b(engineering|frontend|backend|software|technical|problem.solving|programming|developer|technology)\b/.test(lower);
  const hasMotivation = /\b(enjoy|interested|passionate|love|like|curious|motivated|challenging|learning)\b/.test(lower);
  const hasPersonalDetail = /\b(hobby|photography|music|sports|reading|outside|outside academics|creative|volunteer)\b/.test(lower);
  const coveredAreas = [hasEducation, hasExperience, hasSkills, hasMotivation, hasPersonalDetail].filter(Boolean).length;

  // This is a transparent introduction rubric, not the DSA model. It rewards
  // a concise, structured overview with education, relevant experience,
  // engineering interests, motivation and one personal detail.
  let score = 7.2 + coveredAreas * 0.35;
  if (words.length >= 65 && words.length <= 180) score += 0.25;
  else if (words.length >= 35 && words.length <= 220) score += 0.1;
  if (text.split(/[.!?]+/).filter((part) => part.trim()).length >= 2) score += 0.15;
  if (words.length < 20) score = Math.min(score, 6.5);
  score = Math.round(Math.min(9.5, Math.max(5.5, score)) * 10) / 10;

  const strengths = [
    ...(hasEducation ? ["Clearly establishes academic background and current stage of study."] : []),
    ...(hasExperience ? ["Provides relevant practical experience or project context."] : []),
    ...(hasSkills ? ["Connects experience to engineering and problem-solving interests."] : []),
    ...(hasMotivation ? ["Communicates genuine motivation and curiosity."] : []),
    ...(hasPersonalDetail ? ["Adds a personal interest that makes the introduction more memorable."] : []),
    ...(words.length >= 35 && words.length <= 180 ? ["Gives enough detail while keeping the introduction focused."] : []),
  ];
  const weaknesses = coveredAreas >= 4 && words.length >= 45
    ? []
    : ["Consider adding one concrete achievement or explaining your personal contribution to an experience."];

  return {
    score,
    technicalKnowledge: score,
    problemSolving: score,
    communication: Math.min(10, score + 0.2),
    relevance: Math.min(10, score + 0.1),
    confidence: score,
    behavioral: Math.min(10, score + 0.2),
    jobSkills: score,
    strengths,
    weaknesses,
    feedback: `Introduction assessed with the communication and behavioral rubric (${coveredAreas}/5 content areas covered). This score is separate from the DSA technical assessment.`,
    shouldFollowUp: false,
  };
}

export async function analyzeCandidateAnswer(
  context: InterviewContext,
  answer: string,
): Promise<AIAnswerAnalysis> {
  const question = getBankQuestionByText(context.currentQuestion || "");
  // Question position is not a reliable signal: interviews can begin with DSA.
  // Bank questions take precedence; only an explicit self-introduction prompt
  // is routed to the fixed communication/behavioral rubric.
  const prompt = context.currentQuestion || "";
  const isOpeningIntroduction =
    !question &&
    /\\b(introduce yourself|tell me about yourself|walk me through your background)\\b/i.test(prompt);

  if (isOpeningIntroduction) {
    return evaluateIntroduction(answer);
  }

  // The DSA answer grader is only applicable to questions in the technical bank.
  if (!question) {
    return {
      score: 5,
      strengths: [],
      weaknesses: [],
      feedback: "No automated score is available for this question type.",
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
