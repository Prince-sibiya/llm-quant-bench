import json
from collections import Counter
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "data" / "questions.jsonl"


def load():
    return [json.loads(line) for line in PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_forty_valid_questions():
    qs = load()
    assert len(qs) == 40
    assert len({q["id"] for q in qs}) == 40
    for q in qs:
        assert len(q["choices"]) == 4
        assert len(set(q["choices"])) == 4, f"duplicate options in {q['id']}"
        assert q["answer"] in "ABCD"


def test_answer_letters_are_balanced():
    counts = Counter(q["answer"] for q in load())
    assert set(counts.values()) == {10}
