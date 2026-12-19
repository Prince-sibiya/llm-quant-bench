"""Generate data/questions.jsonl.

Each item is (question, correct answer, [three wrong answers]). The correct answer
is placed at position A, B, C, D in rotation, so the answer letters are balanced
(10 of each across 40 questions). That stops a model scoring well by always
guessing the same letter.

Run:  python scripts/build_questions.py
"""
import json
from pathlib import Path

ITEMS = [
    ("What is the capital city of Australia?", "Canberra", ["Sydney", "Melbourne", "Perth"]),
    ("What is the chemical symbol for gold?", "Au", ["Ag", "Gd", "Go"]),
    ("What is 7 multiplied by 8?", "56", ["54", "58", "64"]),
    ("Which planet is closest to the Sun?", "Mercury", ["Venus", "Earth", "Mars"]),
    ("Which is the largest ocean on Earth?", "Pacific Ocean", ["Atlantic Ocean", "Indian Ocean", "Arctic Ocean"]),
    ("What is the binary number 1010 in decimal?", "10", ["8", "12", "14"]),
    ("Which HTTP status code means 'Not Found'?", "404", ["200", "301", "500"]),
    ("Which language is mainly used to style web pages?", "CSS", ["HTML", "SQL", "Python"]),
    ("Which gas do plants absorb from the air for photosynthesis?", "Carbon dioxide", ["Oxygen", "Nitrogen", "Hydrogen"]),
    ("What is the square root of 144?", "12", ["10", "11", "14"]),
    ("Who wrote the play 'Romeo and Juliet'?", "William Shakespeare", ["Charles Dickens", "Jane Austen", "J.R.R. Tolkien"]),
    ("Which is the longest river in Africa?", "Nile", ["Congo", "Niger", "Zambezi"]),
    ("Which SQL keyword is used to retrieve data from a table?", "SELECT", ["GET", "FETCH", "PULL"]),
    ("At sea level, at what temperature does water boil in degrees Celsius?", "100", ["90", "110", "212"]),
    ("What is the official currency of South Africa?", "Rand", ["Dollar", "Pound", "Naira"]),
    ("How many sides does a hexagon have?", "6", ["5", "7", "8"]),
    ("Which data structure follows the Last-In, First-Out (LIFO) principle?", "Stack", ["Queue", "Array", "Graph"]),
    ("Which is the largest planet in our solar system?", "Jupiter", ["Saturn", "Neptune", "Earth"]),
    ("What is 15% of 200?", "30", ["20", "25", "35"]),
    ("Which of these is a valid Python list?", "[1, 2, 3]", ["(1, 2, 3)", "{1, 2, 3}", "<1, 2, 3>"]),
    ("Which part of a cell is known as its powerhouse?", "Mitochondria", ["Nucleus", "Ribosome", "Golgi apparatus"]),
    ("In which year did humans first land on the Moon?", "1969", ["1959", "1965", "1975"]),
    ("What does CPU stand for?", "Central Processing Unit", ["Computer Personal Unit", "Central Program Utility", "Core Processing Unit"]),
    ("What is the smallest prime number?", "2", ["0", "1", "3"]),
    ("At what temperature does water freeze in degrees Fahrenheit?", "32", ["0", "100", "212"]),
    ("Which organ pumps blood around the human body?", "Heart", ["Liver", "Lungs", "Kidney"]),
    ("What is the time complexity of binary search on a sorted array?", "O(log n)", ["O(n)", "O(n^2)", "O(1)"]),
    ("What is the capital city of Japan?", "Tokyo", ["Kyoto", "Osaka", "Nagoya"]),
    ("Which of these animals is a mammal?", "Dolphin", ["Shark", "Trout", "Octopus"]),
    ("What is 2 raised to the power of 10?", "1024", ["512", "1000", "2048"]),
    ("Which protocol is used for secure web browsing?", "HTTPS", ["FTP", "HTTP", "SMTP"]),
    ("Which of these is the hardest natural substance?", "Diamond", ["Quartz", "Steel", "Granite"]),
    ("How many continents are there on Earth (using the common seven-continent model)?", "7", ["5", "6", "8"]),
    ("Which Git command creates a local copy of a remote repository?", "git clone", ["git init", "git merge", "git push"]),
    ("What is the approximate speed of light in a vacuum?", "300,000,000 m/s", ["3,000,000 m/s", "30,000,000 m/s", "30,000,000,000 m/s"]),
    ("Which of these is an operating system kernel rather than a programming language?", "Linux", ["Rust", "Go", "Swift"]),
    ("What is the sum of the interior angles of a triangle?", "180 degrees", ["90 degrees", "270 degrees", "360 degrees"]),
    ("Who developed the theory of general relativity?", "Albert Einstein", ["Isaac Newton", "Niels Bohr", "Galileo Galilei"]),
    ("Which vitamin does the human body produce when skin is exposed to sunlight?", "Vitamin D", ["Vitamin A", "Vitamin C", "Vitamin B12"]),
    ("Which country has the largest land area in the world?", "Russia", ["Canada", "China", "United States"]),
]

LETTERS = "ABCD"


def build():
    rows = []
    for i, (question, correct, wrong) in enumerate(ITEMS):
        pos = i % 4
        choices = list(wrong)
        choices.insert(pos, correct)
        rows.append({"id": f"q{i + 1:02d}", "question": question,
                     "choices": choices, "answer": LETTERS[pos]})
    return rows


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "questions.jsonl"
    rows = build()
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"Wrote {len(rows)} questions to {out}")
