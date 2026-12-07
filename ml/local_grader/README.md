# Legacy local DSA baseline (not used by the application)

This folder contains an earlier TF-IDF/Ridge baseline kept for experiment history and comparison. It is **not** the active interview scoring model.

The active application scoring path uses the project-trained fine-tuned DistilRoBERTa model in `ml/grading/model_service.py`, served on port 8000. Its dataset and training code live under `ml/grading/` and `ml/training/`.

Do not start this service for the current application and do not configure `DOMAIN_GRADER_URL`. Use the project model setup in the main [README](../../README.md).
