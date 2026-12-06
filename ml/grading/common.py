"""Shared helpers for building the answer-grading dataset (Python 3.9+)."""
import hashlib
import json
import re
from pathlib import Path
from typing import Dict, Iterable, List

ROOT = Path(__file__).resolve().parents[2]
GRADING_DIR = ROOT / "ml" / "grading"
SOURCES_DIR = GRADING_DIR / "data" / "sources"
DATA_DIR = GRADING_DIR / "data"
REVIEW_DIR = GRADING_DIR / "review"
QUESTION_BANKS = ROOT / "ml" / "dataset"

LABELS = ("correct", "partial", "wrong")
# Split by question, never by answer, so a question seen in training never appears in val/test.
SPLIT_RATIOS = (("train", 70), ("val", 15), ("test", 15))


# Questions that ask (nearly) the same thing. Every group stays together in one split.
# Found by comparing question texts; add to this list when build_dataset.py or a reviewer finds more.
REPEATED_QUESTIONS = (
    ("mohler-E02.Q01", "mohler-E11.Q01"),  # class definition
    ("mohler-E03.Q01", "mohler-E11.Q04"),  # function signature
    ("mohler-E03.Q07", "mohler-E11.Q06"),  # iteration and recursion
    ("mohler-E04.Q02", "mohler-E11.Q08"),  # string type and char array
    ("mohler-E04.Q03", "mohler-E07.Q04"),  # passing by reference
    ("mohler-E04.Q04", "mohler-E11.Q07"),  # static array
    ("mohler-E05.Q02", "mohler-E12.Q04"),  # selection sort
    ("mohler-E06.Q01", "mohler-E12.Q01"),  # pointer
    ("mohler-E07.Q02", "mohler-E12.Q05"),  # linked lists over arrays
    ("mohler-E07.Q06", "mohler-E07.Q07"),  # doubly-linked list pros and cons
    ("mohler-E08.Q02", "mohler-E12.Q07"),  # stack operations
    ("mohler-E09.Q01", "mohler-E12.Q06"),  # queue
    ("mohler-E10.Q07", "mohler-E12.Q10"),  # search steps in a BST
    ("dsa-str-001", "dsa-hash-107", "dsa-hash-121"),  # longest distinct substring
    ("dsa-tree-102", "dsa-tree-117", "dsa-tree-118"),  # tree traversals
    ("dsa-tree-108", "dsa-tree-109"),  # rebuild tree from traversals
    ("dsa-rec-123", "dsa-rec-124"),  # power of three / four
    ("dsa-arr-111", "dsa-arr-112", "dsa-arr-117"),  # single number
    ("dsa-ss-122", "dsa-ss-123"),  # array intersection
    ("dsa-ll-111", "dsa-tree-111"),  # sorted data to balanced BST
    ("dsa-tree-107", "dsa-tree-113"),  # maximum / minimum depth
)
_GROUP_KEY = {qid: group[0] for group in REPEATED_QUESTIONS for qid in group}


def normalise(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def label_for(score: float) -> str:
    """Maps a 0-1 score to a coarse label."""
    if score >= 0.8:
        return "correct"
    if score >= 0.4:
        return "partial"
    return "wrong"


def group_of(question_id: str) -> str:
    return _GROUP_KEY.get(question_id, question_id)


def same_group(a: str, b: str) -> bool:
    return group_of(a) == group_of(b)


def split_for(group_key: str) -> str:
    """Deterministic train/val/test assignment from a question id (repeats share a split)."""
    group_key = _GROUP_KEY.get(group_key, group_key)
    bucket = int(hashlib.md5(group_key.encode("utf-8")).hexdigest(), 16) % 100
    upper = 0
    for name, share in SPLIT_RATIOS:
        upper += share
        if bucket < upper:
            return name
    return SPLIT_RATIOS[-1][0]


def make_example(
    *,
    example_id: str,
    source: str,
    domain: str,
    question_id: str,
    question: str,
    reference_answer: str,
    student_answer: str,
    score: float,
    key_points: List[str] = None,
    key_points_covered: List[int] = None,
    topic: str = None,
    difficulty: str = None,
    meta: Dict = None,
) -> Dict:
    score = round(min(max(float(score), 0.0), 1.0), 4)
    return {
        "example_id": example_id,
        "source": source,
        "domain": domain,
        "question_id": question_id,
        "topic": topic,
        "difficulty": difficulty,
        "question": question.strip(),
        "reference_answer": reference_answer.strip(),
        "key_points": key_points or [],
        "student_answer": student_answer.strip(),
        "score": score,
        "label": label_for(score),
        "key_points_covered": key_points_covered,
        "split": split_for(question_id),
        "meta": meta or {},
    }


def load_questions() -> List[Dict]:
    """All questions from every ml/dataset/<domain>/questions.json."""
    questions = []
    for file in sorted(QUESTION_BANKS.glob("*/questions.json")):
        questions.extend(json.loads(file.read_text(encoding="utf-8")))
    return questions


def write_jsonl(path: Path, rows: Iterable[Dict]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count


def read_jsonl(path: Path) -> List[Dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def print_counts(title: str, rows: List[Dict], key: str) -> None:
    counts: Dict[str, int] = {}
    for row in rows:
        value = str(row.get(key))
        counts[value] = counts.get(value, 0) + 1
    print(f"  {title}: " + ", ".join(f"{name} {count}" for name, count in sorted(counts.items())))
