"""Turn raw model text into a letter choice, and build the prompt."""
import re

LETTERS = "ABCD"

# Order matters: strictest pattern first.
_LEADING = re.compile(r"^\W*([ABCD])(?![A-Za-z])")
_ANSWER_IS = re.compile(r"(?i:answer\s*(?:is|:))\s*\W*([ABCD])(?![A-Za-z])")
_STANDALONE = re.compile(r"(?<![A-Za-z])([ABCD])(?![A-Za-z])")


def extract_choice(text):
    """Return 'A'-'D' from a model reply, or None if no choice is found.

    Accepts 'B', 'B.', '(C)', 'The answer is D'. Only uppercase letters count,
    so the article 'a' in 'answer is a dolphin' is not read as option A.
    Known limit: a reply that starts with the article 'A' is read as option A.
    The prompt asks for a single letter, so this is rare.
    """
    if not text:
        return None
    t = text.strip()
    for pattern in (_LEADING, _ANSWER_IS, _STANDALONE):
        m = pattern.search(t)
        if m:
            return m.group(1).upper()
    return None


def build_prompt(question):
    """Build the multiple-choice prompt for one question dict."""
    lines = [
        "Answer the following multiple-choice question. "
        "Reply with only the letter of the correct option.",
        "",
        f"Question: {question['question']}",
    ]
    for letter, choice in zip(LETTERS, question["choices"]):
        lines.append(f"{letter}. {choice}")
    lines.append("Answer:")
    return "\n".join(lines)
