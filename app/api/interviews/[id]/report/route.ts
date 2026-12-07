import { NextResponse } from "next/server";

import { auth } from "@/auth";
import { prisma } from "@/lib/db/prisma";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(_request: Request, context: RouteContext) {
  try {
    const session = await auth();
    if (!session?.user?.id) {
      return NextResponse.json({ error: "You must be logged in." }, { status: 401 });
    }

    const { id } = await context.params;
    const report = await prisma.interviewReport.findUnique({
      where: { interviewId: id },
      include: {
        interview: {
          select: {
            createdById: true,
            title: true,
            jobTitle: true,
            status: true,
            answers: { select: { id: true, question: { select: { type: true, question: true } } } },
            questions: { select: { type: true, question: true } },
            evaluations: {
              include: { answer: { include: { question: { select: { type: true, question: true } } } }, evaluator: { select: { name: true } } },
              orderBy: { createdAt: "desc" },
            },
          },
        },
      },
    });

    if (!report) {
      return NextResponse.json({ error: "The final report is not available yet." }, { status: 404 });
    }

    const isCandidate = report.candidateId === session.user.id;
    const isInterviewCreator = report.interview.createdById === session.user.id;
    const isAdmin = session.user.role === "ADMIN";

    if (!isCandidate && !isInterviewCreator && !isAdmin) {
      return NextResponse.json({ error: "You are not allowed to view this report." }, { status: 403 });
    }

    const aiEvaluations = report.interview.evaluations.filter(
      (evaluation) => evaluation.source === "AI" && evaluation.answerId,
    );
    const humanEvaluation = report.interview.evaluations.find((evaluation) => evaluation.source === "HUMAN") ?? null;
    const roundScore = (values: number[]) => values.length
      ? Math.round((values.reduce((sum, score) => sum + score, 0) / values.length) * 10) / 10
      : null;
    const isIntroductionQuestion = (question: string, type: string) =>
      type === "INTRODUCTION" || /hello, welcome to your interview/i.test(question);
    const aiScoreValues = aiEvaluations.flatMap((evaluation) => {
      const question = evaluation.answer?.question;
      const type = question?.type;
      return type === "TECHNICAL" || type === "PROBLEM_SOLVING"
        ? [evaluation.technicalKnowledge]
        : [];
    });
    const aiOverallScore = roundScore(aiScoreValues);
    const aiBehavioralValues = aiEvaluations
      .filter((evaluation) => {
        const question = evaluation.answer?.question;
        return question && (question.type === "BEHAVIORAL" || isIntroductionQuestion(question.question, question.type));
      })
      .map((evaluation) => evaluation.behavioral);
    const aiBehavioralScore = roundScore(aiBehavioralValues);
    const hasBehavioralQuestion = report.interview.questions.some(
      (question) => question.type === "BEHAVIORAL" || isIntroductionQuestion(question.question, question.type),
    );
    const humanOverallKeys = [
      "technicalKnowledge", "problemSolving", "communication", "relevance",
      "confidence", "jobSkills", ...(hasBehavioralQuestion ? ["behavioral"] : []),
    ];
    const humanCompetencyKeys = [
      "communication", "relevance", "confidence", "jobSkills",
      ...(hasBehavioralQuestion ? ["behavioral"] : []),
    ];
    const humanOverallScore = humanEvaluation
      ? roundScore(humanOverallKeys.map((key) => humanEvaluation[key as keyof typeof humanEvaluation] as number))
      : null;
    const humanCompetencyScore = humanEvaluation
      ? roundScore(humanCompetencyKeys.map((key) => humanEvaluation[key as keyof typeof humanEvaluation] as number))
      : null;
    const aiTechnical = aiEvaluations
      .filter((evaluation) => evaluation.answer?.question.type === "TECHNICAL" || evaluation.answer?.question.type === "PROBLEM_SOLVING")
      .map((evaluation) => evaluation.technicalKnowledge);
    const combinedOverallScore = aiTechnical.length && humanCompetencyScore !== null
      ? Math.round(((roundScore(aiTechnical)! + humanCompetencyScore) / 2) * 10) / 10
      : null;
    const recommendation =
      combinedOverallScore === null ? "Awaiting both AI technical and human competency assessments" :
      combinedOverallScore >= 8 ? "Strong performance" :
      combinedOverallScore >= 6.5 ? "Good progress — review the improvement areas" :
      combinedOverallScore >= 5 ? "Developing — focus on the improvement areas" :
      "Further review recommended";
    const evaluatedAnswerCount = new Set(aiEvaluations.map((evaluation) => evaluation.answerId)).size;
    const summary = `Reviewed ${report.interview.answers.length} submitted answer(s). ${evaluatedAnswerCount} answer(s) received an AI evaluation. The combined score weights AI technical answer quality and human-rated competencies equally. The opening introduction is assessed separately for communication and behavioral competencies. Answers without an evaluation are not counted as zero.`;
    const reportFields = {
      id: report.id,
      interviewId: report.interviewId,
      candidateId: report.candidateId,
      strengths: report.strengths,
      weaknesses: report.weaknesses,
      createdAt: report.createdAt,
      updatedAt: report.updatedAt,
    };

    return NextResponse.json({
      report: { ...reportFields, overallScore: combinedOverallScore, aiOverallScore, aiBehavioralScore, humanOverallScore, humanCompetencyScore, combinedOverallScore, recommendation, summary },
    });
  } catch (error) {
    console.error("Fetch interview report failed:", error);
    return NextResponse.json({ error: "Could not load the interview report." }, { status: 500 });
  }
}
