# IntervueAI Fairness, Scoring and Model Card

## Purpose

IntervueAI is a human + AI interview support platform. It structures a technical interview, provides rubric-based feedback on DSA answers, and lets an interviewer submit an independent assessment. It is decision support, not an automated hiring decision.

## What is evaluated

- **AI technical answer quality:** used for technical and problem-solving questions. The local DSA grader receives the question, reference answer, key points and candidate response.
- **Human competencies:** the interviewer independently rates technical knowledge, problem solving, communication, answer relevance, confidence, behavioral competencies and job skills.
- **Combined final score:** when both assessments exist, the combined score is 50% AI technical answer quality and 50% human-rated non-technical competencies (communication, relevance, confidence, job skills, plus behavioral when the interview contains a behavioral question). Human technical/problem-solving ratings remain visible in the human section but are not counted a second time in the combined score.

If either required component is missing, the platform does not fabricate a combined score. Answers without an AI evaluation are not converted to zero.

## Technical question process

- The checked-in DSA bank contains 315 questions: 125 easy, 125 medium and 65 hard.
- Questions carry reference answers and explicit rubric key points.
- The selector adapts difficulty using the last two answer scores: strong recent scores can increase difficulty; weak recent scores can reduce it; otherwise it maintains the configured level.
- Already-used question IDs are excluded during a live room to avoid repeating the same bank question within that process.

Adaptive difficulty means two candidates may not receive identical questions. The system uses difficulty labels and rubric points, but this is not a fully controlled psychometric assessment.

## Local DSA grader

- Model: TF-IDF features with Ridge regression.
- Training examples: 2,205 rubric-derived synthetic answer variants generated from the question bank.
- Training supervision: synthetic rubric-coverage variants, not human-graded candidate answers.
- Scoring: 75% explicit rubric-point coverage + 25% regressor prediction.
- Feedback lists covered rubric points and missing points to make the estimate easier to inspect.

The model is a compact local baseline intended for a low-cost demonstration. The training data does not establish real-world accuracy, calibration, inter-rater agreement or demographic fairness. No claim of bias-free or validated hiring-grade performance is made.

## Fairness-oriented safeguards currently implemented

1. **Structured criteria:** technical answers are assessed against explicit question-specific key points rather than an unrestricted, opaque prompt alone.
2. **Inspectable feedback:** covered and missing points are returned with the estimate.
3. **Role separation:** the AI DSA score is not used as a proxy for communication, confidence, behavioral ability or job skills.
4. **Human oversight:** an interviewer can independently assess the candidate and the report shows this separately.
5. **Transparent combination:** the report discloses the 50/50 combination and the dimensions included in the human component.
6. **Missing-data handling:** unscored answers are marked as not evaluated rather than treated as zero.
7. **Reduced public privilege escalation:** public registration creates candidate accounts; interviewer access is provisioned separately.

## Known limitations and risks

- Synthetic training examples can differ substantially from natural candidate answers.
- Rubric coverage uses token/phrase overlap and a few explicit code-pattern checks. Paraphrases, unusual but correct approaches, spelling, verbosity or answer style can cause false misses or matches.
- Adaptive difficulty can make raw scores less directly comparable across candidates.
- The platform does not currently run a demographic subgroup fairness audit, calibration study, or formal human-versus-model agreement study.
- Human ratings can also contain subjective judgement; the platform records them but does not eliminate that risk.
- A combined score should not be used as the sole basis for hiring, rejection, ranking or other consequential decisions.

## Recommended validation before consequential use

1. Collect a consented, representative set of real candidate answers.
2. Have multiple trained human reviewers score answers independently using the same rubric.
3. Measure agreement, calibration and error rates by question difficulty and topic.
4. Where lawful and appropriate, conduct privacy-protective subgroup error analysis.
5. Review false negatives where correct paraphrases are marked missing.
6. Recalibrate or retrain only after documented evaluation; retain a human appeal/review path.

## Suggested explanation for a project review

"IntervueAI supports fairness through structured DSA questions, explicit answer rubrics, transparent scoring, separation of technical scoring from communication and behavioral assessment, and independent human review. The final score combines AI technical quality with human-rated competencies, and missing evaluations are not treated as zero. We are careful not to claim that the model is bias-free: it is a synthetic-data baseline and still needs validation on representative, human-scored answers before any real hiring use."
