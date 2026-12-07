# Local DSA answer grader

This is the active offline DSA answer-grading service used by the application. It loads the already-trained TF-IDF + Ridge model from `ml/models/local-dsa-grader/model.joblib`; it does not train on application startup.

The model combines its learned prediction with explicit question-bank rubric-point coverage. The rubric feedback lists covered and missing points. Its training examples are generated from the authored reference answers and key points, so this is a lightweight demo grader rather than a model validated on a representative set of real candidate answers.

## Run the service

From the repository root, activate your existing Python environment and install dependencies only if needed:

```bash
python -m pip install -r ml/local_grader/requirements.txt
python -m uvicorn ml.local_grader.service:app --host 127.0.0.1 --port 8001
```

The health endpoint is `http://127.0.0.1:8001/health`. The model file is a local artifact and is intentionally not committed to Git. Do not run the training script unless you explicitly intend to retrain it.
