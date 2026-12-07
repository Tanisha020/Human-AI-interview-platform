-- Preserve decimal scores from the local DSA grader.
-- Existing integer scores remain intact; AI scores are recovered from their
-- recorded feedback where the grader included its original decimal estimate.
ALTER TABLE "Evaluation"
  ALTER COLUMN "technicalKnowledge" TYPE DOUBLE PRECISION USING "technicalKnowledge"::DOUBLE PRECISION,
  ALTER COLUMN "problemSolving" TYPE DOUBLE PRECISION USING "problemSolving"::DOUBLE PRECISION,
  ALTER COLUMN "communication" TYPE DOUBLE PRECISION USING "communication"::DOUBLE PRECISION,
  ALTER COLUMN "relevance" TYPE DOUBLE PRECISION USING "relevance"::DOUBLE PRECISION,
  ALTER COLUMN "confidence" TYPE DOUBLE PRECISION USING "confidence"::DOUBLE PRECISION,
  ALTER COLUMN "behavioral" TYPE DOUBLE PRECISION USING "behavioral"::DOUBLE PRECISION,
  ALTER COLUMN "jobSkills" TYPE DOUBLE PRECISION USING "jobSkills"::DOUBLE PRECISION;

UPDATE "Evaluation"
SET "technicalKnowledge" = substring("feedback" from 'estimated ([0-9]+[.][0-9]+|[0-9]+)/10')::DOUBLE PRECISION
WHERE "source" = 'AI'
  AND "feedback" ~ 'estimated [0-9]+([.][0-9]+)?/10';
