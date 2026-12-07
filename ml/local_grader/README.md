# Local DSA answer grader

This is the active offline DSA answer-grading service used by the application. It loads the already-trained TF-IDF + Ridge model from `ml/models/local-dsa-grader/model.joblib`; it does not train on application startup.

The grader scores explicit question-bank rubric-point coverage. The TF-IDF + Ridge model estimate is retained as a diagnostic only and cannot lower the rubric score. The rubric feedback lists covered and missing points. The model's training examples are generated from authored reference answers and key points, so it is not validated on a representative set of real candidate answers.

## Run the service

From the repository root, activate your existing Python environment and install dependencies only if needed:

```bash
python -m pip install -r ml/local_grader/requirements.txt
python -m uvicorn ml.local_grader.service:app --host 127.0.0.1 --port 8001
```

The health endpoint is `http://127.0.0.1:8001/health`. The model file is a local artifact and is intentionally not committed to Git. Do not run the training script unless you explicitly intend to retrain it.


## Scoring calibration

The grader uses rubric coverage as the score and reports the TF-IDF/Ridge estimate for diagnostics only. Rubric matching recognizes equivalent pseudocode and common formulations (for example, left/right pointers, swapping while moving inward, and comparing against nums[k - 1] in a sorted-array deduplication solution). Constraints explicitly stated in the question, such as the input being sorted, are included when checking rubric evidence.
