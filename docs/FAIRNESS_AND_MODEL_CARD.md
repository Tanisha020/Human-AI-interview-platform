# IntervueAI Fairness, Scoring and Model Card

## Purpose

IntervueAI is a human + AI interview support platform. It structures technical interviews, estimates technical answer quality with a project-trained model, and records an independent human interviewer assessment. It is decision support, not an automated hiring decision.

## Model used by the application

The live scoring path uses the project's fine-tuned DistilRoBERTa sequence-regression model, served locally through FastAPI and Transformers. It predicts one answer-quality score on a 0–1 training scale, returned to the platform as 0–10.

The repository contains a 4,039-example dataset (2,929 train, 468 validation, 642 test), a question-grouped split procedure, training and cross-validation code, round-one validation results and a Colab round-two notebook. Dataset sources include human-graded Mohler short-answer responses and DSA rubric-derived examples. The trained checkpoint is kept outside Git and must be supplied locally to the model service.

The current application sends question + reference answer as sequence one and candidate response as sequence two, matching the training tokenizer format. The model produces one technical answer-quality estimate. It does not independently predict communication, confidence, behavioral ability or job skills. The current question flow uses the offline DSA bank; Ollama and hosted LLM inference are not required.

## What is evaluated

- **AI technical answer quality:** used for technical and problem-solving questions only.
- **Human competencies:** the interviewer independently rates technical knowledge, problem solving, communication, answer relevance, confidence, behavioral competencies and job skills.
- **Combined final score:** when both assessments exist, the score is 50% average AI technical answer quality and 50% average applicable human-rated competencies (communication, relevance, confidence, job skills, plus behavioral when the interview includes a behavioral question). Human technical/problem-solving ratings remain visible but are not counted a second time.

If either required component is missing, the platform withholds the combined score. Introduction prompts and unanswered questions are not technical failures and must not be treated as zero-scored evidence.

## Fairness-oriented safeguards

1. **Consistent technical criteria:** the same question bank entries carry reference answers and structured key points.
2. **Role separation:** the model's technical score is not represented as communication, confidence, behavioral ability or job skills.
3. **Independent human assessment:** interviewers assess broader competencies separately; the report keeps the AI and human assessments distinguishable.
4. **Transparent combination:** the report explains the 50/50 weighting and excludes human technical scores from the combined calculation to avoid double-counting technical ability.
5. **Missing-data handling:** a combined score is not fabricated when either component is absent; unanswered questions are not converted to zero.
6. **Controlled access:** public registration creates candidate accounts; interviewer/admin access is provisioned separately.
7. **Reviewability:** answer-level scores, feedback, human assessments and report details are retained for review.

These controls improve consistency and transparency. They do not establish that the system is bias-free.

## Known limitations and risks

- Mohler data is an external short-answer dataset from a C++/data-structures course; its distribution may not match modern software engineering interviews or the DSA question bank.
- DSA template answers are partly rubric-derived and can make generated-answer metrics optimistic. Source-specific validation results must be reported separately.
- The model returns a single technical score; it does not independently score all human competency dimensions.
- The model can misjudge paraphrases, unusual but valid approaches, concise answers and domain-specific terminology.
- Adaptive difficulty means candidates may receive different questions, making raw scores less directly comparable.
- Human interviewer scores can also contain subjective judgement; the platform records them but does not eliminate that risk.
- The repository does not establish demographic subgroup fairness, calibration across candidate populations or hiring validity.
- The combined score must not be used as the sole basis for hiring, rejection, ranking or other consequential decisions.

## Validation required before consequential use

1. Evaluate the selected checkpoint on the held-out test set once, after model selection is complete.
2. Have multiple reviewers independently score a representative sample of real DSA candidate answers using the same rubric.
3. Calculate Pearson correlation, Quadratic Weighted Kappa, mean absolute error and label agreement; report metrics separately by data source.
4. Inspect false negatives for correct paraphrases and false positives for keyword overlap without understanding.
5. Where lawful and appropriate, conduct privacy-protective subgroup error analysis and calibration checks.
6. Retain a human review and appeal path; retrain only after documented evaluation.

## Suggested project-review explanation

"IntervueAI uses a project-trained DistilRoBERTa answer-grading model for technical answer quality and an offline DSA question bank. The AI score is not reused as a measure of communication or confidence. A human interviewer independently assesses broader competencies, and the combined score is shown only when both assessments are available. This separation, consistent question criteria, transparent reporting and human oversight are fairness-oriented safeguards; we do not claim the model is bias-free or independently validated for hiring."
