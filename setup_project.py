"""One-file installer for the llm-quant-bench project.

Usage (run it from inside the project folder to update it in place):
    python setup_project.py . --force       # update the folder you are in
    python setup_project.py                 # create a new ./llm-quant-bench
    python setup_project.py my-folder       # create ./my-folder

Existing files are skipped unless you pass --force, so your edits are safe.
Your .venv and downloaded models are never touched.
"""
import sys
from pathlib import Path

FILES = {
    '.github/workflows/ci.yml': r'''name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install pyyaml psutil matplotlib pytest
      - run: pytest -q
      # Pipeline smoke test on synthetic data. Real model benchmarks run locally.
      - run: PYTHONPATH=src python -m qbench run --config config.mock.yaml
      - run: PYTHONPATH=src python -m qbench check --config config.mock.yaml
''',

    '.gitignore': r'''models/
results/
results_mock/
__pycache__/
*.pyc
.venv/
.pytest_cache/
*.egg-info/
''',

    'README.md': r'''# llm-quant-bench

Measures how much faster and smaller a small AI model gets when it is compressed
(quantised), and how much answer quality it loses, then checks the results against
pass/fail rules you set in advance.

> **Status:** the pipeline, scoring, rules and report are tested (see Tests). The real-model
> numbers below are still to be filled in after your first run on your own machine.

## The four-part summary

1. **Problem.** Running AI models is expensive. Compressing a model makes it smaller and
   faster but can make its answers worse. How much of each, on ordinary hardware?
2. **What I built.** A command-line tool that runs one open model at three compression
   levels, measures speed, memory and answer quality, applies acceptance rules, and writes
   a report with charts.
3. **What I measured.** *(Fill in after your run.)* Example: "On a Ryzen 3 laptop with 8 GB
   RAM, `q4_k_m` was X times faster than `q8_0` and used Y% less memory, with a Z-point
   change in accuracy."
4. **Limitations.** One model, one machine, CPU only, 40 multiple-choice questions (so
   accuracy has a wide margin of error), approximate token counting. See below.

## How it works

```
config.yaml ──► qbench run ──► one subprocess per model ──► results/raw/<model>.json
                                   │  load model
                                   │  quality: 40 questions, temperature 0
                                   │  speed: 3 prompts x 5 repeats, warm-up discarded
                                   │  peak RAM sampled every 50 ms
                                   ▼
                        qbench report ──► results.csv, summary.png, tradeoff.png, report.md
                                          + acceptance rules ──► PASS/FAIL + recommended model
```

Each model runs in its **own process**, so memory from an earlier model cannot inflate the
next one's peak RAM reading.

## Metrics

| Metric | How it is measured |
|---|---|
| Accuracy | Share of 40 multiple-choice questions answered correctly, with a 95% Wilson interval |
| Tokens/s | Tokens after the first, divided by the time they took. Mean ± sd over 15 timed runs |
| First-token time | Time from sending the prompt to the first output. p50 and p95 |
| Peak RAM | Maximum resident memory of the benchmark process |
| File size | Size of the model file on disk |

## Setup (Windows, macOS or Linux)

You need Python 3.10 or newer and Git.

```bash
# 1. Get the code and create an isolated environment
git clone <your-repo-url> llm-quant-bench
cd llm-quant-bench
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux

# 2. Install the project's libraries
pip install -r requirements.txt
pip install -e .

# 3. Install llama.cpp's Python bindings (CPU build)
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

If step 3 tries to compile and fails on Windows, install the free "Build Tools for Visual
Studio" (C++ workload) and retry, or check the llama-cpp-python README for current install
options.

```bash
# 4. Download the models (about 3.5 GB in total: use Wi-Fi)
python scripts/download_models.py

# 5. Run everything
python -m qbench run --config config.yaml
```

Open `results/report.md` for the report and `results/summary.png` for the charts.

**Before you run:** open `config.yaml`, check the model file names against the Hugging Face
page for `Qwen/Qwen2.5-1.5B-Instruct-GGUF`, and settle the `rules` section. Do not change the
rules after seeing results.

**For a clean benchmark:** plug in the laptop, close other programs (browsers especially),
and do not use the machine while it runs. The first full run takes roughly 20 to 50 minutes
on a modest CPU.

## Acceptance rules

Set before the first run and never changed afterwards. A model must pass every rule to be
recommended; the recommendation is the smallest file that does.

| Rule | Limit | Why this limit |
|---|---|---|
| Quality drop vs `q8_0` | 10 points | 4 of 40 questions. Catches large losses; cannot resolve small ones with this question set |
| Accuracy floor | 60% | Random guessing scores 25%, so below 60% the model is not reliably answering |
| Unparsed answers | 5% | Above this, the score measures formatting failures rather than knowledge |
| Tokens per second | at least 5 | About human reading speed, the lowest usable chat speed |
| p95 first-token time | at most 3 s | Longest typical wait before the answer starts |
| Peak RAM | at most 2048 MB | 25% of an 8 GB machine, leaving room for everything else |

The p95 is taken over 15 timed runs, so it is close to the worst observed value.

## Commands

| Command | What it does |
|---|---|
| `python -m qbench run` | Measure every model, then build the report |
| `python -m qbench report` | Rebuild the report from saved results |
| `python -m qbench check` | Exit code 1 if no model passes every rule (for CI) |
| `python -m qbench run-one --model q4_k_m` | Measure a single model |

## Trying it without any model

`config.mock.yaml` uses a synthetic backend, so you can see the whole pipeline work in seconds:

```bash
python -m qbench run --config config.mock.yaml
```

Everything it produces is stamped **SYNTHETIC DATA**. It exists to test the tool, not to
measure anything.

## Tests

```bash
pytest -q
```

Covers the statistics, answer parsing, question-set integrity (40 questions, 10 of each
answer letter), every acceptance rule failing and passing, and an end-to-end run on the mock
backend. CI runs the tests plus a synthetic pipeline run on every push.

## Results

*(Paste your `results/summary.png` and the table from `results/report.md` here after your run,
and note your exact hardware.)*

## Limitations (read before quoting any number)

- **Small question set.** With 40 questions, one question is 2.5 points. Accuracy differences
  within the reported interval are not evidence of a real quality difference.
- **Easy questions.** General-knowledge multiple choice mostly tests whether a model is badly
  broken, not subtle quality loss. Heavier compression may look better here than it is on harder tasks.
- **One model, one machine.** Results do not transfer to other models or hardware.
- **CPU only.** No GPU results. This is not a datacentre-scale benchmark.
- **Approximate tokens.** Each streamed text chunk is counted as one token. This is close but not exact.
- **Memory.** Memory-mapped model files only count once the operating system has loaded those pages.
- **Answer parsing.** A reply that begins with the article "A" is read as option A. The prompt asks for
  a single letter, so this is rare, and `unparsed` counts replies with no letter at all.

## Project layout

```
config.yaml            real benchmark settings and acceptance rules
config.mock.yaml       synthetic settings for tests and CI
data/questions.jsonl   the 40 questions (generated by scripts/build_questions.py)
src/qbench/            backends, runner, scoring, rules, report, CLI
tests/                 pytest tests
scripts/               model downloader, question generator
```
''',

    'config.mock.yaml': r'''# Synthetic config used by the tests and CI. No model files needed.
# Every result from this file is marked SYNTHETIC in the report.

model_dir: models
results_dir: results_mock

models:
  - name: fp_baseline
    mock: {accuracy: 0.90, tokens_per_sec: 150, ttft_s: 0.01, memory_mb: 80, file_size_mb: 1600, seed: 1}
  - name: mid_compression
    mock: {accuracy: 0.85, tokens_per_sec: 300, ttft_s: 0.01, memory_mb: 40, file_size_mb: 940, seed: 2}
  - name: heavy_compression
    mock: {accuracy: 0.55, tokens_per_sec: 450, ttft_s: 0.01, memory_mb: 25, file_size_mb: 650, seed: 3}

inference: {n_ctx: 1024, seed: 0}

quality:
  questions_path: data/questions.jsonl
  max_tokens: 8

speed:
  max_tokens: 30
  warmup: 1
  repeats: 2
  prompts: ["prompt one", "prompt two", "prompt three"]

rules:
  baseline: fp_baseline
  max_quality_drop_points: 10
  min_accuracy_pct: 60
  max_unparsed_pct: 5
  min_tokens_per_sec: 100
  max_peak_memory_mb: 2000
  max_p95_ttft_s: 1
''',

    'config.yaml': r'''# Real benchmark config. Edit the rules BEFORE your first run, then leave them alone.
# Moving a threshold after seeing the numbers makes the pass/fail check meaningless.

model_dir: models
results_dir: results

# Three compression levels of the same model. Check the exact file names on the
# Hugging Face page for repo_id before downloading; they occasionally change.
models:
  - name: q8_0          # least compressed: used as the quality baseline
    repo_id: Qwen/Qwen2.5-1.5B-Instruct-GGUF
    filename: qwen2.5-1.5b-instruct-q8_0.gguf
  - name: q4_k_m        # popular middle ground
    repo_id: Qwen/Qwen2.5-1.5B-Instruct-GGUF
    filename: qwen2.5-1.5b-instruct-q4_k_m.gguf
  - name: q2_k          # most compressed: expect a quality drop
    repo_id: Qwen/Qwen2.5-1.5B-Instruct-GGUF
    filename: qwen2.5-1.5b-instruct-q2_k.gguf

inference:
  n_ctx: 1024
  n_threads: null   # null = llama.cpp default. Try your physical core count if results look slow.
  seed: 0

quality:
  questions_path: data/questions.jsonl
  max_tokens: 8     # the answer is a single letter

speed:
  max_tokens: 128
  warmup: 1         # throwaway runs before timing starts
  repeats: 5        # timed runs per prompt (3 prompts x 5 = 15 timed runs)
  prompts:
    - "Explain in simple terms how a computer stores files on a hard drive."
    - "Write a short story about a lighthouse keeper who finds a message in a bottle."
    - "List the main differences between a stack and a queue, with a small example of each."

# Acceptance rules. Written for an 8 GB, CPU-only laptop BEFORE any real run.
# FROZEN once you start: do not edit after seeing results.
rules:
  baseline: q8_0                # compression is judged against this model

  # --- Quality ---
  max_quality_drop_points: 10   # vs baseline. 10 points = 4 of 40 questions. With only 40
                                # questions this catches big losses, not small ones.
  min_accuracy_pct: 60          # absolute floor for every model (random guessing scores 25%)
  max_unparsed_pct: 5           # replies with no A-D letter. If higher, the score is
                                # measuring formatting failures, not knowledge.

  # --- Speed ---
  min_tokens_per_sec: 5         # about human reading speed: the lowest usable chat speed
  max_p95_ttft_s: 3             # slowest typical wait before the first word appears

  # --- Memory ---
  max_peak_memory_mb: 2048      # 25% of an 8 GB machine, leaving room for the OS and other apps
''',

    'data/questions.jsonl': r'''{"id": "q01", "question": "What is the capital city of Australia?", "choices": ["Canberra", "Sydney", "Melbourne", "Perth"], "answer": "A"}
{"id": "q02", "question": "What is the chemical symbol for gold?", "choices": ["Ag", "Au", "Gd", "Go"], "answer": "B"}
{"id": "q03", "question": "What is 7 multiplied by 8?", "choices": ["54", "58", "56", "64"], "answer": "C"}
{"id": "q04", "question": "Which planet is closest to the Sun?", "choices": ["Venus", "Earth", "Mars", "Mercury"], "answer": "D"}
{"id": "q05", "question": "Which is the largest ocean on Earth?", "choices": ["Pacific Ocean", "Atlantic Ocean", "Indian Ocean", "Arctic Ocean"], "answer": "A"}
{"id": "q06", "question": "What is the binary number 1010 in decimal?", "choices": ["8", "10", "12", "14"], "answer": "B"}
{"id": "q07", "question": "Which HTTP status code means 'Not Found'?", "choices": ["200", "301", "404", "500"], "answer": "C"}
{"id": "q08", "question": "Which language is mainly used to style web pages?", "choices": ["HTML", "SQL", "Python", "CSS"], "answer": "D"}
{"id": "q09", "question": "Which gas do plants absorb from the air for photosynthesis?", "choices": ["Carbon dioxide", "Oxygen", "Nitrogen", "Hydrogen"], "answer": "A"}
{"id": "q10", "question": "What is the square root of 144?", "choices": ["10", "12", "11", "14"], "answer": "B"}
{"id": "q11", "question": "Who wrote the play 'Romeo and Juliet'?", "choices": ["Charles Dickens", "Jane Austen", "William Shakespeare", "J.R.R. Tolkien"], "answer": "C"}
{"id": "q12", "question": "Which is the longest river in Africa?", "choices": ["Congo", "Niger", "Zambezi", "Nile"], "answer": "D"}
{"id": "q13", "question": "Which SQL keyword is used to retrieve data from a table?", "choices": ["SELECT", "GET", "FETCH", "PULL"], "answer": "A"}
{"id": "q14", "question": "At sea level, at what temperature does water boil in degrees Celsius?", "choices": ["90", "100", "110", "212"], "answer": "B"}
{"id": "q15", "question": "What is the official currency of South Africa?", "choices": ["Dollar", "Pound", "Rand", "Naira"], "answer": "C"}
{"id": "q16", "question": "How many sides does a hexagon have?", "choices": ["5", "7", "8", "6"], "answer": "D"}
{"id": "q17", "question": "Which data structure follows the Last-In, First-Out (LIFO) principle?", "choices": ["Stack", "Queue", "Array", "Graph"], "answer": "A"}
{"id": "q18", "question": "Which is the largest planet in our solar system?", "choices": ["Saturn", "Jupiter", "Neptune", "Earth"], "answer": "B"}
{"id": "q19", "question": "What is 15% of 200?", "choices": ["20", "25", "30", "35"], "answer": "C"}
{"id": "q20", "question": "Which of these is a valid Python list?", "choices": ["(1, 2, 3)", "{1, 2, 3}", "<1, 2, 3>", "[1, 2, 3]"], "answer": "D"}
{"id": "q21", "question": "Which part of a cell is known as its powerhouse?", "choices": ["Mitochondria", "Nucleus", "Ribosome", "Golgi apparatus"], "answer": "A"}
{"id": "q22", "question": "In which year did humans first land on the Moon?", "choices": ["1959", "1969", "1965", "1975"], "answer": "B"}
{"id": "q23", "question": "What does CPU stand for?", "choices": ["Computer Personal Unit", "Central Program Utility", "Central Processing Unit", "Core Processing Unit"], "answer": "C"}
{"id": "q24", "question": "What is the smallest prime number?", "choices": ["0", "1", "3", "2"], "answer": "D"}
{"id": "q25", "question": "At what temperature does water freeze in degrees Fahrenheit?", "choices": ["32", "0", "100", "212"], "answer": "A"}
{"id": "q26", "question": "Which organ pumps blood around the human body?", "choices": ["Liver", "Heart", "Lungs", "Kidney"], "answer": "B"}
{"id": "q27", "question": "What is the time complexity of binary search on a sorted array?", "choices": ["O(n)", "O(n^2)", "O(log n)", "O(1)"], "answer": "C"}
{"id": "q28", "question": "What is the capital city of Japan?", "choices": ["Kyoto", "Osaka", "Nagoya", "Tokyo"], "answer": "D"}
{"id": "q29", "question": "Which of these animals is a mammal?", "choices": ["Dolphin", "Shark", "Trout", "Octopus"], "answer": "A"}
{"id": "q30", "question": "What is 2 raised to the power of 10?", "choices": ["512", "1024", "1000", "2048"], "answer": "B"}
{"id": "q31", "question": "Which protocol is used for secure web browsing?", "choices": ["FTP", "HTTP", "HTTPS", "SMTP"], "answer": "C"}
{"id": "q32", "question": "Which of these is the hardest natural substance?", "choices": ["Quartz", "Steel", "Granite", "Diamond"], "answer": "D"}
{"id": "q33", "question": "How many continents are there on Earth (using the common seven-continent model)?", "choices": ["7", "5", "6", "8"], "answer": "A"}
{"id": "q34", "question": "Which Git command creates a local copy of a remote repository?", "choices": ["git init", "git clone", "git merge", "git push"], "answer": "B"}
{"id": "q35", "question": "What is the approximate speed of light in a vacuum?", "choices": ["3,000,000 m/s", "30,000,000 m/s", "300,000,000 m/s", "30,000,000,000 m/s"], "answer": "C"}
{"id": "q36", "question": "Which of these is an operating system kernel rather than a programming language?", "choices": ["Rust", "Go", "Swift", "Linux"], "answer": "D"}
{"id": "q37", "question": "What is the sum of the interior angles of a triangle?", "choices": ["180 degrees", "90 degrees", "270 degrees", "360 degrees"], "answer": "A"}
{"id": "q38", "question": "Who developed the theory of general relativity?", "choices": ["Isaac Newton", "Albert Einstein", "Niels Bohr", "Galileo Galilei"], "answer": "B"}
{"id": "q39", "question": "Which vitamin does the human body produce when skin is exposed to sunlight?", "choices": ["Vitamin A", "Vitamin C", "Vitamin D", "Vitamin B12"], "answer": "C"}
{"id": "q40", "question": "Which country has the largest land area in the world?", "choices": ["Canada", "China", "United States", "Russia"], "answer": "D"}
''',

    'pyproject.toml': r'''[project]
name = "llm-quant-bench"
version = "0.1.0"
description = "Benchmark a small LLM at different quantisation levels with pass/fail acceptance rules"
requires-python = ">=3.10"
dependencies = ["pyyaml>=6.0", "psutil>=5.9", "matplotlib>=3.7"]

[project.scripts]
qbench = "qbench.cli:main"

[build-system]
requires = ["setuptools>=61"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
''',

    'requirements.txt': r'''pyyaml>=6.0
psutil>=5.9
matplotlib>=3.7
huggingface_hub>=0.23
pytest>=7.0
# llama-cpp-python is installed separately: see README, Setup step 3.
''',

    'scripts/build_questions.py': r'''"""Generate data/questions.jsonl.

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
''',

    'scripts/download_models.py': r'''"""Download the model files listed in config.yaml from Hugging Face.

    python scripts/download_models.py [--config config.yaml]

Each file is several hundred MB to ~1.6 GB. Use Wi-Fi. Files already present are skipped.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from qbench.config import load_config  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        sys.exit("Install huggingface_hub first:  pip install huggingface_hub")
    cfg = load_config(args.config)
    cfg["model_dir"].mkdir(parents=True, exist_ok=True)
    for m in cfg["models"]:
        if "filename" not in m:
            continue
        target = cfg["model_dir"] / m["filename"]
        if target.exists():
            print(f"Already have {m['filename']}")
            continue
        print(f"Downloading {m['filename']} ...")
        hf_hub_download(repo_id=m["repo_id"], filename=m["filename"], local_dir=cfg["model_dir"])
    print("Done.")


if __name__ == "__main__":
    main()
''',

    'src/qbench/__init__.py': r'''"""qbench: benchmark a small LLM at different quantisation levels."""
__version__ = "0.1.0"
''',

    'src/qbench/__main__.py': r'''import sys
from .cli import main

sys.exit(main())
''',

    'src/qbench/backends.py': r'''"""Model backends.

LlamaCppBackend runs a real GGUF model with llama-cpp-python.
MockBackend produces synthetic output so the pipeline can be tested (and run in
CI) without downloading any model. Results from it are always marked synthetic.
"""
import random
import time


class LlamaCppBackend:
    def __init__(self, model_path, n_ctx=1024, n_threads=None, seed=0):
        self.model_path = str(model_path)
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self.seed = seed
        self._llm = None

    def load(self):
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise RuntimeError(
                "llama-cpp-python is not installed. See the Setup section of the README."
            ) from exc
        kwargs = dict(model_path=self.model_path, n_ctx=self.n_ctx,
                      seed=self.seed, verbose=False)
        if self.n_threads:
            kwargs["n_threads"] = self.n_threads
        self._llm = Llama(**kwargs)

    def stream(self, prompt, max_tokens):
        """Yield text chunks. Each chunk is roughly one token."""
        chunks = self._llm.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.0,
            stream=True,
        )
        for chunk in chunks:
            delta = chunk["choices"][0].get("delta", {})
            text = delta.get("content")
            if text:
                yield text

    def close(self):
        self._llm = None


def _wait(seconds):
    """Precise short delay.

    time.sleep() on Windows only wakes about every 15 ms, which makes a fast mock
    model (say 300 tokens/s = 3 ms per token) measure far too slow. Spinning on the
    clock is exact on every platform and fine for these tiny waits.
    """
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        pass


class MockBackend:
    """Synthetic backend: correct with probability `accuracy`, fixed speed."""

    is_mock = True

    def __init__(self, accuracy=0.8, tokens_per_sec=100.0, ttft_s=0.01,
                 memory_mb=0, oracle=None, seed=0):
        self.accuracy = accuracy
        self.tokens_per_sec = tokens_per_sec
        self.ttft_s = ttft_s
        self.memory_mb = memory_mb
        self.oracle = oracle or {}
        self._rng = random.Random(seed)
        self._ballast = None

    def load(self):
        if self.memory_mb:
            # Allocate and touch real memory so peak-RAM measurement has something to see.
            self._ballast = bytearray(b"\x01") * (int(self.memory_mb) * 1024 * 1024)

    def stream(self, prompt, max_tokens):
        _wait(self.ttft_s)
        correct = self.oracle.get(prompt)
        if correct is not None:
            if self._rng.random() < self.accuracy:
                yield correct
            else:
                yield self._rng.choice([c for c in "ABCD" if c != correct])
            return
        for _ in range(max_tokens):
            _wait(1.0 / self.tokens_per_sec)
            yield "word "

    def close(self):
        self._ballast = None
''',

    'src/qbench/cli.py': r'''"""Command line interface.

    python -m qbench run      --config config.yaml   # measure every model, then report
    python -m qbench report   --config config.yaml   # rebuild report from saved results
    python -m qbench check    --config config.yaml   # exit 1 if no model passes the rules
    python -m qbench run-one  --config config.yaml --model q4_k_m   (used internally)
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import report
from .backends import LlamaCppBackend, MockBackend
from .config import ConfigError, load_config, load_questions
from .rules import evaluate, recommend
from .runner import run_model
from .scoring import build_prompt


def _make_backend(model_cfg, cfg, questions):
    """Return (backend, file_size_mb)."""
    if "mock" in model_cfg:
        m = dict(model_cfg["mock"])
        size = m.pop("file_size_mb", 0)
        oracle = {build_prompt(q): q["answer"] for q in questions}
        return MockBackend(oracle=oracle, **m), size
    path = Path(cfg["model_dir"]) / model_cfg["filename"]
    if not path.exists():
        raise ConfigError(f"Model file not found: {path}\nRun: python scripts/download_models.py")
    inf = cfg["inference"]
    backend = LlamaCppBackend(path, n_ctx=inf.get("n_ctx", 1024),
                              n_threads=inf.get("n_threads"), seed=inf.get("seed", 0))
    return backend, path.stat().st_size / (1024 * 1024)


def cmd_run_one(args):
    cfg = load_config(args.config)
    model = next((m for m in cfg["models"] if m["name"] == args.model), None)
    if model is None:
        raise ConfigError(f"No model named '{args.model}' in config")
    questions = load_questions(cfg["quality"]["questions_path"])
    backend, size = _make_backend(model, cfg, questions)
    result = run_model(model, backend, cfg, questions, size)
    raw = Path(cfg["results_dir"]) / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / f"{model['name']}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    q, s = result["quality"], result["speed"]
    print(f"  {model['name']}: accuracy {q['accuracy']:.0%}, {s['tps_mean']:.1f} tok/s, "
          f"peak {result['peak_rss_mb']:.0f} MB")
    return 0


def cmd_run(args):
    cfg = load_config(args.config)
    failures = 0
    for m in cfg["models"]:
        print(f"Running {m['name']} ...", flush=True)
        # Each model runs in its own process so peak memory is not polluted by earlier models.
        proc = subprocess.run([sys.executable, "-m", "qbench", "run-one",
                               "--config", str(args.config), "--model", m["name"]])
        if proc.returncode != 0:
            failures += 1
            print(f"  {m['name']} failed (exit code {proc.returncode})", file=sys.stderr)
    cmd_report(args)
    return 1 if failures else 0


def cmd_report(args):
    cfg = load_config(args.config)
    results, evals, pick = report.generate(cfg)
    print(f"\nReport written to {Path(cfg['results_dir']) / 'report.md'}")
    for e in evals:
        print(f"  {e['name']}: {'PASS' if e['passed'] else 'FAIL'}")
    print(f"Recommended: {pick or 'none'}")
    return 0


def cmd_check(args):
    cfg = load_config(args.config)
    results = report.load_results(cfg)
    if not results:
        print("No results found. Run the benchmark first.", file=sys.stderr)
        return 2
    evals = evaluate(results, cfg["rules"])
    pick = recommend(results, evals)
    for e in evals:
        print(f"{e['name']}: {'PASS' if e['passed'] else 'FAIL'}")
    if pick is None:
        print("No model passes every rule.", file=sys.stderr)
        return 1
    print(f"OK. Recommended: {pick}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="qbench", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("run", cmd_run), ("report", cmd_report), ("check", cmd_check),
                     ("run-one", cmd_run_one)):
        p = sub.add_parser(name)
        p.add_argument("--config", default="config.yaml")
        if name == "run-one":
            p.add_argument("--model", required=True)
        p.set_defaults(func=fn)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ConfigError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
''',

    'src/qbench/config.py': r'''"""Load and validate config.yaml."""
import json
from pathlib import Path

import yaml


class ConfigError(Exception):
    pass


REQUIRED = ("models", "quality", "speed", "rules")


def load_config(path):
    path = Path(path).resolve()
    if not path.exists():
        raise ConfigError(f"Config file not found: {path}")
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    for key in REQUIRED:
        if key not in cfg:
            raise ConfigError(f"Config is missing the '{key}' section")
    if not cfg["models"]:
        raise ConfigError("Config lists no models")
    names = [m["name"] for m in cfg["models"]]
    if len(set(names)) != len(names):
        raise ConfigError("Model names must be unique")
    base = path.parent
    cfg["_base"] = base
    cfg.setdefault("model_dir", "models")
    cfg.setdefault("results_dir", "results")
    cfg.setdefault("inference", {})
    cfg["model_dir"] = base / cfg["model_dir"]
    cfg["results_dir"] = base / cfg["results_dir"]
    cfg["quality"]["questions_path"] = base / cfg["quality"]["questions_path"]
    rules = cfg["rules"]
    if rules.get("baseline") not in names:
        raise ConfigError("rules.baseline must be one of the model names")
    return cfg


def load_questions(path):
    questions = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            questions.append(json.loads(line))
    return questions
''',

    'src/qbench/report.py': r'''"""Aggregate per-model JSON results into a CSV, charts and a Markdown report."""
import csv
import json
from pathlib import Path

from .rules import evaluate, recommend


def load_results(cfg):
    raw_dir = Path(cfg["results_dir"]) / "raw"
    results = []
    for m in cfg["models"]:
        f = raw_dir / f"{m['name']}.json"
        if f.exists():
            results.append(json.loads(f.read_text(encoding="utf-8")))
    return results


def write_csv(results, path):
    cols = ["model", "file_size_mb", "accuracy", "ci_low", "ci_high", "correct", "total",
            "unparsed", "tokens_per_sec_mean", "tokens_per_sec_sd", "ttft_p50_s",
            "ttft_p95_s", "peak_rss_mb", "load_s", "synthetic"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in results:
            q, s = r["quality"], r["speed"]
            w.writerow([r["name"], f"{r['file_size_mb']:.0f}", f"{q['accuracy']:.4f}",
                        f"{q['ci_low']:.4f}", f"{q['ci_high']:.4f}", q["correct"], q["total"],
                        q["unparsed"], f"{s['tps_mean']:.2f}", f"{s['tps_sd']:.2f}",
                        f"{s['ttft_p50']:.3f}", f"{s['ttft_p95']:.3f}",
                        f"{r['peak_rss_mb']:.0f}", f"{r['load_s']:.2f}", r["synthetic"]])


def _charts(results, rules, out_dir):
    # Imported here, not at the top: matplotlib is large, and importing it inside the
    # benchmark subprocess would inflate every model's peak-RAM reading.
    import matplotlib

    matplotlib.use("Agg")  # no display needed
    import matplotlib.pyplot as plt

    names = [r["name"] for r in results]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))

    acc = [r["quality"]["accuracy"] * 100 for r in results]
    err_lo = [(r["quality"]["accuracy"] - r["quality"]["ci_low"]) * 100 for r in results]
    err_hi = [(r["quality"]["ci_high"] - r["quality"]["accuracy"]) * 100 for r in results]
    axes[0].bar(names, acc, yerr=[err_lo, err_hi], capsize=4, color="#4C78A8")
    axes[0].set_title("Quality: accuracy % (with 95% interval)")
    axes[0].set_ylim(0, 105)

    tps = [r["speed"]["tps_mean"] for r in results]
    tps_sd = [r["speed"]["tps_sd"] for r in results]
    axes[1].bar(names, tps, yerr=tps_sd, capsize=4, color="#59A14F")
    axes[1].set_title("Speed: tokens per second (mean ± sd)")
    if "min_tokens_per_sec" in rules:
        axes[1].axhline(rules["min_tokens_per_sec"], color="red", ls="--", lw=1, label="minimum")
        axes[1].legend()

    mem = [r["peak_rss_mb"] for r in results]
    axes[2].bar(names, mem, color="#F28E2B")
    axes[2].set_title("Peak RAM (MB)")
    if "max_peak_memory_mb" in rules:
        axes[2].axhline(rules["max_peak_memory_mb"], color="red", ls="--", lw=1, label="limit")
        axes[2].legend()

    for ax in axes:
        ax.tick_params(axis="x", rotation=20)
    if any(r["synthetic"] for r in results):
        fig.suptitle("SYNTHETIC DATA (mock backend): not real measurements", color="red")
    fig.tight_layout()
    fig.savefig(out_dir / "summary.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4.5))
    for r in results:
        x, y = r["speed"]["tps_mean"], r["quality"]["accuracy"] * 100
        ax.scatter(x, y, s=max(r["file_size_mb"] / 4, 30), alpha=0.7)
        ax.annotate(r["name"], (x, y), textcoords="offset points", xytext=(6, 6))
    ax.set_xlabel("Tokens per second (higher is faster)")
    ax.set_ylabel("Accuracy % (higher is better)")
    ax.set_title("Speed vs quality (bubble size = file size)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "tradeoff.png", dpi=130)
    plt.close(fig)


def _fmt_rule(c):
    return f"{'PASS' if c['passed'] else 'FAIL'} ({c['value']:.1f} vs {c['limit']})"


def generate(cfg):
    """Write results.csv, summary.png, tradeoff.png and report.md. Returns (results, evals, pick)."""
    results = load_results(cfg)
    if not results:
        raise RuntimeError("No results found. Run the benchmark first.")
    out = Path(cfg["results_dir"])
    out.mkdir(parents=True, exist_ok=True)
    rules = cfg["rules"]
    evals = evaluate(results, rules)
    pick = recommend(results, evals)

    write_csv(results, out / "results.csv")
    _charts(results, rules, out)

    hw = results[0]["hardware"]
    lines = ["# Benchmark report", ""]
    if any(r["synthetic"] for r in results):
        lines += ["> **SYNTHETIC DATA.** These numbers come from the mock backend and are not "
                  "real model measurements.", ""]
    lines += [f"- Hardware: {hw['processor'] or 'unknown CPU'}, {hw['logical_cpus']} logical CPUs, "
              f"{hw['ram_gb']} GB RAM",
              f"- Platform: {hw['platform']} (Python {hw['python']})",
              f"- Run date (UTC): {results[0]['timestamp']}", "",
              "## Results", "",
              "| Model | File MB | Accuracy | 95% interval | Tokens/s (mean ± sd) | "
              "First token p50 / p95 (s) | Peak RAM MB | Load (s) |",
              "|---|---|---|---|---|---|---|---|"]
    for r in results:
        q, s = r["quality"], r["speed"]
        lines.append(
            f"| {r['name']} | {r['file_size_mb']:.0f} | {q['accuracy'] * 100:.1f}% "
            f"({q['correct']}/{q['total']}) | {q['ci_low'] * 100:.0f}-{q['ci_high'] * 100:.0f}% | "
            f"{s['tps_mean']:.1f} ± {s['tps_sd']:.1f} | {s['ttft_p50']:.2f} / {s['ttft_p95']:.2f} | "
            f"{r['peak_rss_mb']:.0f} | {r['load_s']:.1f} |")
    lines += ["", "![Summary](summary.png)", "", "![Trade-off](tradeoff.png)", "",
              "## Acceptance rules", "",
              f"Baseline model: `{rules['baseline']}`. Thresholds were set before the run.", ""]
    if evals and evals[0]["checks"]:
        heads = [c["rule"] for c in evals[0]["checks"]]
        lines += ["| Model | " + " | ".join(heads) + " | Overall |",
                  "|---|" + "---|" * (len(heads) + 1)]
        for e in evals:
            lines.append(f"| {e['name']} | " + " | ".join(_fmt_rule(c) for c in e["checks"])
                         + f" | **{'PASS' if e['passed'] else 'FAIL'}** |")
    lines += ["", f"**Recommended model:** `{pick}`" if pick else
              "**Recommended model:** none. No model passed every rule.",
              "(Smallest file that passes all rules.)", "",
              "## How to read this", "",
              "- Accuracy comes from a small question set, so the interval is wide. Differences "
              "smaller than the interval are not evidence of a real quality gap.",
              "- Tokens/s is measured on generation after the first token, over repeated runs, "
              "with warm-up runs discarded.",
              "- Peak RAM is this process's resident memory, sampled every 50 ms. Memory-mapped "
              "model files count once their pages are touched.",
              "- Results apply to this machine only."]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return results, evals, pick
''',

    'src/qbench/rules.py': r'''"""Pass/fail acceptance rules.

Decide the thresholds BEFORE looking at results, then leave them alone. Moving a
limit after seeing the numbers makes the check meaningless.
"""


def evaluate(results, rules):
    """Check every model against the rules.

    results: list of per-model result dicts (as written by runner.run_model).
    rules:   the 'rules' section of the config.
    Returns a list of {name, passed, checks:[{rule, value, limit, passed}]}.
    """
    baseline = next(r for r in results if r["name"] == rules["baseline"]) \
        if any(r["name"] == rules["baseline"] for r in results) else None
    evaluations = []
    for r in results:
        checks = []
        if baseline is not None and "max_quality_drop_points" in rules:
            drop = (baseline["quality"]["accuracy"] - r["quality"]["accuracy"]) * 100
            checks.append({"rule": "quality drop (points)", "value": drop,
                           "limit": rules["max_quality_drop_points"],
                           "passed": drop <= rules["max_quality_drop_points"]})
        if "min_accuracy_pct" in rules:
            v = r["quality"]["accuracy"] * 100
            checks.append({"rule": "accuracy % (min)", "value": v,
                           "limit": rules["min_accuracy_pct"],
                           "passed": v >= rules["min_accuracy_pct"]})
        if "max_unparsed_pct" in rules:
            total = r["quality"].get("total") or 1
            v = r["quality"].get("unparsed", 0) / total * 100
            checks.append({"rule": "unparsed answers % (max)", "value": v,
                           "limit": rules["max_unparsed_pct"],
                           "passed": v <= rules["max_unparsed_pct"]})
        if "min_tokens_per_sec" in rules:
            v = r["speed"]["tps_mean"]
            checks.append({"rule": "tokens/s (min)", "value": v,
                           "limit": rules["min_tokens_per_sec"],
                           "passed": v >= rules["min_tokens_per_sec"]})
        if "max_peak_memory_mb" in rules:
            v = r["peak_rss_mb"]
            checks.append({"rule": "peak RAM MB (max)", "value": v,
                           "limit": rules["max_peak_memory_mb"],
                           "passed": v <= rules["max_peak_memory_mb"]})
        if "max_p95_ttft_s" in rules:
            v = r["speed"]["ttft_p95"]
            checks.append({"rule": "p95 first-token s (max)", "value": v,
                           "limit": rules["max_p95_ttft_s"],
                           "passed": v <= rules["max_p95_ttft_s"]})
        evaluations.append({"name": r["name"], "passed": all(c["passed"] for c in checks),
                            "checks": checks})
    return evaluations


def recommend(results, evaluations):
    """Smallest model file that passes every rule (ties: faster wins). None if none pass."""
    passing = {e["name"] for e in evaluations if e["passed"]}
    candidates = [r for r in results if r["name"] in passing]
    if not candidates:
        return None
    candidates.sort(key=lambda r: (r["file_size_mb"], -r["speed"]["tps_mean"]))
    return candidates[0]["name"]
''',

    'src/qbench/runner.py': r'''"""Measure one model: load time, quality, speed, peak memory."""
import os
import platform
import threading
import time
from datetime import datetime, timezone

import psutil

from .scoring import build_prompt, extract_choice
from .stats import mean, percentile, stdev, wilson_interval


class PeakMemory:
    """Context manager that samples this process's RSS and keeps the maximum."""

    def __init__(self, interval=0.05):
        self.interval = interval
        self._proc = psutil.Process(os.getpid())
        self._stop = threading.Event()
        self._thread = None
        self.peak_bytes = 0

    def sample(self):
        rss = self._proc.memory_info().rss
        if rss > self.peak_bytes:
            self.peak_bytes = rss
        return rss

    def _loop(self):
        while not self._stop.is_set():
            self.sample()
            self._stop.wait(self.interval)

    def __enter__(self):
        self.sample()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._thread.join()
        self.sample()

    @property
    def peak_mb(self):
        return self.peak_bytes / (1024 * 1024)


def hardware_info():
    return {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "logical_cpus": os.cpu_count(),
        "ram_gb": round(psutil.virtual_memory().total / 1024 ** 3, 1),
        "python": platform.python_version(),
    }


def run_quality(backend, questions, max_tokens):
    """Ask every question once (temperature 0) and score the answers."""
    records = []
    for q in questions:
        reply = "".join(backend.stream(build_prompt(q), max_tokens))
        predicted = extract_choice(reply)
        records.append({
            "id": q["id"], "expected": q["answer"], "predicted": predicted,
            "raw": reply.strip(), "correct": predicted == q["answer"],
        })
    correct = sum(r["correct"] for r in records)
    total = len(records)
    low, high = wilson_interval(correct, total)
    return {
        "correct": correct, "total": total,
        "accuracy": correct / total if total else 0.0,
        "ci_low": low, "ci_high": high,
        "unparsed": sum(r["predicted"] is None for r in records),
        "records": records,
    }


def _timed_generation(backend, prompt, max_tokens):
    """One generation. Returns (time_to_first_token_s, tokens, tokens_per_sec)."""
    start = time.perf_counter()
    first = None
    tokens = 0
    for _ in backend.stream(prompt, max_tokens):
        now = time.perf_counter()
        if first is None:
            first = now
        tokens += 1
    end = time.perf_counter()
    if first is None:
        return None
    ttft = first - start
    gen_time = end - first
    # Tokens after the first one, divided by the time they took.
    tps = (tokens - 1) / gen_time if tokens > 1 and gen_time > 0 else 0.0
    return ttft, tokens, tps


def run_speed(backend, prompts, max_tokens, repeats, warmup):
    """Time generation. Warm-up runs are discarded."""
    for _ in range(warmup):
        _timed_generation(backend, prompts[0], max_tokens)
    runs = []
    for prompt in prompts:
        for _ in range(repeats):
            result = _timed_generation(backend, prompt, max_tokens)
            if result is None:
                continue
            ttft, tokens, tps = result
            runs.append({"ttft_s": ttft, "tokens": tokens, "tokens_per_sec": tps})
    tps_values = [r["tokens_per_sec"] for r in runs]
    ttft_values = [r["ttft_s"] for r in runs]
    return {
        "runs": runs,
        "tps_mean": mean(tps_values), "tps_sd": stdev(tps_values),
        "ttft_p50": percentile(ttft_values, 50), "ttft_p95": percentile(ttft_values, 95),
    }


def run_model(model_cfg, backend, cfg, questions, file_size_mb):
    """Run the full measurement for one model and return a JSON-ready dict."""
    with PeakMemory() as mem:
        t0 = time.perf_counter()
        backend.load()
        load_s = time.perf_counter() - t0
        quality = run_quality(backend, questions, cfg["quality"]["max_tokens"])
        sp = cfg["speed"]
        speed = run_speed(backend, sp["prompts"], sp["max_tokens"], sp["repeats"], sp["warmup"])
    backend.close()
    return {
        "name": model_cfg["name"],
        "synthetic": bool(getattr(backend, "is_mock", False)),
        "file_size_mb": file_size_mb,
        "load_s": load_s,
        "peak_rss_mb": mem.peak_mb,
        "quality": quality,
        "speed": speed,
        "hardware": hardware_info(),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
''',

    'src/qbench/scoring.py': r'''"""Turn raw model text into a letter choice, and build the prompt."""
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
''',

    'src/qbench/stats.py': r'''"""Small statistics helpers (no third-party dependencies)."""
import math


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def stdev(xs):
    """Sample standard deviation. Returns 0.0 for fewer than two values."""
    n = len(xs)
    if n < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def percentile(xs, p):
    """Percentile p (0-100) using linear interpolation between ranks."""
    if not xs:
        return float("nan")
    s = sorted(xs)
    k = (len(s) - 1) * p / 100.0
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return s[int(k)]
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def wilson_interval(successes, total, z=1.96):
    """95% Wilson score interval for a proportion.

    With only 40 questions, accuracy is noisy. This shows how noisy.
    """
    if total == 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))
''',

    'tests/test_pipeline.py': r'''"""End-to-end test on the mock backend: measure, save, report."""
import json
import shutil
import tempfile
from pathlib import Path

from qbench.cli import main

ROOT = Path(__file__).resolve().parent.parent


def make_workdir():
    work = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "config.mock.yaml", work / "config.mock.yaml")
    (work / "data").mkdir()
    shutil.copy(ROOT / "data" / "questions.jsonl", work / "data" / "questions.jsonl")
    return work


def test_full_mock_run_produces_report():
    work = make_workdir()
    cfg = str(work / "config.mock.yaml")
    for name in ("fp_baseline", "mid_compression", "heavy_compression"):
        assert main(["run-one", "--config", cfg, "--model", name]) == 0
    assert main(["report", "--config", cfg]) == 0

    out = work / "results_mock"
    for f in ("results.csv", "report.md", "summary.png", "tradeoff.png"):
        assert (out / f).exists(), f
    report = (out / "report.md").read_text(encoding="utf-8")
    assert "SYNTHETIC DATA" in report
    assert "Recommended model" in report

    raw = json.loads((out / "raw" / "heavy_compression.json").read_text(encoding="utf-8"))
    assert raw["synthetic"] is True
    assert raw["quality"]["total"] == 40
    assert raw["speed"]["tps_mean"] > 0
    # The 0.55-accuracy model must score clearly below the 0.90 one.
    base = json.loads((out / "raw" / "fp_baseline.json").read_text(encoding="utf-8"))
    assert raw["quality"]["accuracy"] < base["quality"]["accuracy"]
    shutil.rmtree(work)


def test_check_fails_when_no_results():
    work = make_workdir()
    assert main(["check", "--config", str(work / "config.mock.yaml")]) == 2
    shutil.rmtree(work)


def test_missing_model_file_gives_clear_error():
    work = make_workdir()
    cfg_path = work / "config.yaml"
    shutil.copy(ROOT / "config.yaml", cfg_path)
    assert main(["run-one", "--config", str(cfg_path), "--model", "q4_k_m"]) == 2
    shutil.rmtree(work)
''',

    'tests/test_questions.py': r'''import json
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
''',

    'tests/test_rules.py': r'''from qbench.rules import evaluate, recommend


def fake(name, acc, tps, mem, ttft95, size, unparsed=0):
    return {"name": name, "file_size_mb": size, "peak_rss_mb": mem,
            "quality": {"accuracy": acc, "total": 40, "unparsed": unparsed},
            "speed": {"tps_mean": tps, "ttft_p95": ttft95}}


RULES = {"baseline": "big", "max_quality_drop_points": 10, "min_accuracy_pct": 60,
         "max_unparsed_pct": 5, "min_tokens_per_sec": 5,
         "max_peak_memory_mb": 3000, "max_p95_ttft_s": 5}


def by_name(evals):
    return {e["name"]: e for e in evals}


def test_baseline_has_zero_quality_drop():
    results = [fake("big", 0.9, 8, 2000, 1, 1600)]
    e = by_name(evaluate(results, RULES))["big"]
    drop = next(c for c in e["checks"] if c["rule"].startswith("quality"))
    assert drop["value"] == 0 and e["passed"]


def test_each_rule_can_fail():
    results = [fake("big", 0.9, 8, 2000, 1, 1600),
               fake("lossy", 0.7, 12, 800, 1, 650),     # quality drop 20 points
               fake("slow", 0.9, 3, 800, 1, 900),       # too slow
               fake("hungry", 0.9, 9, 3500, 1, 900),    # too much RAM
               fake("laggy", 0.9, 9, 800, 9, 900)]      # slow first token
    e = by_name(evaluate(results, RULES))
    assert e["big"]["passed"]
    for name in ("lossy", "slow", "hungry", "laggy"):
        assert not e[name]["passed"], name


def test_recommend_smallest_passing_file():
    results = [fake("big", 0.9, 8, 2000, 1, 1600),
               fake("mid", 0.85, 10, 1200, 1, 940),
               fake("lossy", 0.5, 20, 700, 1, 650)]
    evals = evaluate(results, RULES)
    assert recommend(results, evals) == "mid"


def test_recommend_none_when_nothing_passes():
    results = [fake("big", 0.9, 1, 2000, 1, 1600)]
    assert recommend(results, evaluate(results, RULES)) is None


def test_accuracy_floor_applies_even_to_the_baseline():
    # A weak baseline would make the relative-drop rule meaningless, so the floor catches it.
    results = [fake("big", 0.5, 8, 2000, 1, 1600)]
    e = by_name(evaluate(results, RULES))["big"]
    assert not e["passed"]
    assert any(c["rule"].startswith("accuracy") and not c["passed"] for c in e["checks"])


def test_unparsed_answers_rule():
    results = [fake("big", 0.9, 8, 2000, 1, 1600),
               fake("messy", 0.9, 9, 800, 1, 900, unparsed=4)]   # 10% unparsed
    e = by_name(evaluate(results, RULES))
    assert e["big"]["passed"]
    assert not e["messy"]["passed"]
''',

    'tests/test_scoring.py': r'''from qbench.scoring import build_prompt, extract_choice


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
''',

    'tests/test_stats.py': r'''import math

from qbench.stats import mean, percentile, stdev, wilson_interval


def test_mean_and_stdev():
    assert mean([1, 2, 3, 4]) == 2.5
    assert math.isclose(stdev([2, 4, 4, 4, 5, 5, 7, 9]), 2.13809, rel_tol=1e-4)
    assert stdev([5]) == 0.0


def test_percentile_interpolates():
    xs = [1, 2, 3, 4, 5]
    assert percentile(xs, 50) == 3
    assert percentile(xs, 0) == 1
    assert percentile(xs, 100) == 5
    assert math.isclose(percentile([10, 20], 95), 19.5)


def test_percentile_empty_is_nan():
    assert math.isnan(percentile([], 95))


def test_wilson_interval_bounds():
    low, high = wilson_interval(30, 40)
    assert 0 < low < 0.75 < high < 1
    assert wilson_interval(0, 0) == (0.0, 0.0)
    low, high = wilson_interval(40, 40)
    assert high == 1.0 and low > 0.85
''',

}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    root = Path(args[0] if args else "llm-quant-bench")
    written = skipped = 0
    for rel, content in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and not force:
            print(f"skipped (exists): {path}")
            skipped += 1
            continue
        path.write_text(content, encoding="utf-8")
        written += 1
    print(f"\nDone. Wrote {written} files, skipped {skipped}, in: {root.resolve()}")
    if skipped:
        print("Use --force to overwrite the skipped files.")


if __name__ == "__main__":
    main()
