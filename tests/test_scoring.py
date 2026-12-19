from qbench.scoring import build_prompt, extract_choice


def test_plain_letters():
    assert extract_choice("B") == "B"
    assert extract_choice("  C\n") == "C"
    assert extract_choice("D.") == "D"
    assert extract_choice("(A)") == "A"


def test_sentence_forms():
    assert extract_choice("The answer is D") == "D"
    assert extract_choice("I think the answer: C because...") == "C"


def test_article_is_not_an_option():
    assert extract_choice("The answer is a dolphin") is None


def test_unparseable_returns_none():
    assert extract_choice("") is None
    assert extract_choice(None) is None
    assert extract_choice("I don't know") is None
    assert extract_choice("Banana") is None


def test_prompt_contains_all_options():
    q = {"question": "Pick one", "choices": ["w", "x", "y", "z"], "answer": "A"}
    prompt = build_prompt(q)
    for line in ("A. w", "B. x", "C. y", "D. z", "Question: Pick one"):
        assert line in prompt
    assert prompt.endswith("Answer:")
