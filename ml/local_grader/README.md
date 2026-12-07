# Local DSA grader

Train with:

```bash
python -m pip install -r ml/local_grader/requirements.txt
python ml/local_grader/train.py
```

The training script uses the checked-in DSA question bank. For each question, the authored
reference answer and key points are used to create full, partial-coverage, and non-answer
examples. A TF-IDF vectorizer (word unigrams/bigrams) and Ridge regression model learn a
0..1 score. These are rubric-derived weak labels, not human-graded candidate responses.
This small model is intended as an offline demonstration baseline; it must be evaluated
on independently human-scored candidate answers before making accuracy claims.
