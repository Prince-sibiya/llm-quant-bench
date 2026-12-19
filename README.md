# llm-quant-bench

Measures how much faster and smaller a small AI model gets when it is compressed
(quantised), and how much answer quality it loses, then checks the results against
pass/fail rules set before the first run.

> **Status:** two full runs complete on one machine (results below). Accuracy and memory
> repeated closely; speed and the pass/fail verdict did not.

## The four-part summary

1. **Problem.** Running AI models is expensive. Compressing a model makes it smaller and
   faster but can make its answers worse. How much of each, on ordinary hardware?
2. **What I built.** A command-line tool that runs one open model (Qwen2.5-1.5B-Instruct) at
   three compression levels, measures speed, memory and answer quality, applies acceptance
   rules, and writes a report with charts.
3. **What I measured.** On a low-power laptop (Ryzen 3 3250U, CPU only), the middle
   compression level `q4_k_m` matched the least compressed model `q8_0` on accuracy (38/40 in
   both runs) while using 41% less disk space and 34-39% less peak RAM. The most compressed
   level, `q2_k`, answered 7 fewer questions correctly. Speed was less stable: all models ran
   at roughly 3 tokens/s, `q4_k_m` was faster than `q8_0` in both runs (1.9x, then 1.2x),
   and no model reliably reached the 5 tokens/s minimum. Under the rules set in advance,
   `q4_k_m` was recommended in run 1 and no model qualified in run 2.
4. **Limitations.** One model, one machine, two runs, CPU only, 40 easy multiple-choice
   questions (so accuracy has a wide margin of error and both top models hit the ceiling),
   approximate token counting. See the full list below.

## Results

**Hardware and conditions (both runs):** AMD Ryzen 3 3250U (2 cores, 4 threads), 6.0 GB usable
RAM, CPU only, Windows (build 10.0.26200), Python 3.10.0, llama-cpp-python 0.3.2. The laptop was
plugged in, set to the Best performance power mode, with other apps closed and the machine
left untouched while the benchmark ran. The acceptance rules were not changed between runs.

**How the runs differed:** run 1 measured the models with three separate `run-one` commands
(`q2_k`, then `q4_k_m`, then `q8_0`). Run 2 used one continuous `run` command (`q8_0`, then
`q4_k_m`, then `q2_k`). Run 1 was on 6 December 2026 (UTC) and run 2 on 7 December 2026 (UTC).

### Run 1

| Model | File MB | Accuracy | 95% interval | Tokens/s (mean ± sd) | First token p50 / p95 (s) | Peak RAM MB | Load (s) |
|---|---|---|---|---|---|---|---|
| q8_0 | 1807 | 95.0% (38/40) | 83-99% | 2.7 ± 0.9 | 0.25 / 11.52 | 1613 | 7.1 |
| q4_k_m | 1066 | 95.0% (38/40) | 83-99% | 5.0 ± 1.0 | 0.16 / 1.84 | 982 | 3.4 |
| q2_k | 718 | 77.5% (31/40) | 62-88% | 2.8 ± 0.5 | 0.23 / 2.22 | 755 | 3.4 |

![Run 1 summary](docs/run1/summary.png)

### Run 2

| Model | File MB | Accuracy | 95% interval | Tokens/s (mean ± sd) | First token p50 / p95 (s) | Peak RAM MB | Load (s) |
|---|---|---|---|---|---|---|---|
| q8_0 | 1807 | 95.0% (38/40) | 83-99% | 2.8 ± 0.6 | 0.21 / 2.06 | 1613 | 5.4 |
| q4_k_m | 1066 | 95.0% (38/40) | 83-99% | 3.4 ± 0.7 | 0.17 / 2.42 | 1066 | 4.4 |
| q2_k | 718 | 77.5% (31/40) | 62-88% | 3.4 ± 0.5 | 0.17 / 4.48 | 770 | 2.6 |

![Run 2 summary](docs/run2/summary.png)

### Acceptance rules: what failed in each run

`q8_0` is the baseline. Limits are in the rules table further down and were not changed.

| Model | Run 1 | Run 2 |
|---|---|---|
| q8_0 | **FAIL**: speed (2.7 vs 5), p95 first token (11.5 vs 3 s) | **FAIL**: speed (2.8 vs 5) |
| q4_k_m | **PASS** | **FAIL**: speed (3.4 vs 5) |
| q2_k | **FAIL**: quality drop (17.5 vs 10), speed (2.8 vs 5) | **FAIL**: quality drop (17.5 vs 10), speed (3.4 vs 5), p95 first token (4.5 vs 3 s) |
| **Recommended** | `q4_k_m` | none |

The full reports, CSVs, charts and each model's per-question answers are in
[`docs/run1/`](docs/run1/) and [`docs/run2/`](docs/run2/).

### What repeated and what did not

**Repeated across both runs**
- Accuracy was identical for every model (95.0%, 95.0%, 77.5%).
- `q4_k_m` matched `q8_0` on accuracy, with 41% less disk space (1066 vs 1807 MB) and 34-39%
  less peak RAM (982-1066 vs 1613 MB).
- `q2_k` answered 7 fewer questions correctly than `q8_0` and failed the quality rule both times.
  The intervals overlap (62-88% vs 83-99%), so this is suggestive, not conclusive.
- `q2_k` was never faster than `q4_k_m` (2.8 vs 5.0, then 3.4 vs 3.4 tokens/s). On this CPU,
  heavier compression did not buy speed.
- `q4_k_m` was faster than `q8_0` in both runs, but by very different margins (1.9x, then 1.2x).

**Did not repeat**
- `q4_k_m` speed: 5.0 tokens/s in run 1, 3.4 in run 2. That change alone flipped the verdict
  from "recommended" to "fails the speed rule".
- First-token p95: `q8_0` went from 11.5 s to 2.1 s, and `q2_k` from 2.2 s to 4.5 s. With only
  15 timed runs, the p95 is close to the single worst run, so it is very noisy.
- The recommendation: `q4_k_m` in run 1, none in run 2.

**Conclusion.** On this hardware no model reliably reached 5 tokens/s. `q4_k_m` is the best
candidate, because it never failed a rule other than speed in either run, but the rules
as written do not support recommending any model with confidence. The 5 tokens/s limit was
set before the first run and was not moved; in hindsight it was demanding for a 2-core,
low-power CPU.

**Untested explanations.** The run-to-run speed change could be heat or background load
(run 2 ran the models back to back), and the gap between `q8_0` and `q4_k_m` could be
memory-bandwidth limits. None of this was tested.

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
| Peak RAM | at most 2048 MB | Chosen as 25% of an 8 GB machine. The test laptop reports 6.0 GB usable, so this is about a third of its real RAM |

The p95 is taken over 15 timed runs, so it is close to the worst observed value.

## Setup (Windows, macOS or Linux)

You need Python 3.10 or newer and Git. The results above were produced on Windows.

```bash
# 1. Get the code and create an isolated environment
git clone https://github.com/Prince-sibiya/llm-quant-bench.git
cd llm-quant-bench
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux

# 2. Install the project's libraries
pip install -r requirements.txt
pip install -e .

# 3. Install llama.cpp's Python bindings (CPU build, pinned version)
pip install llama-cpp-python==0.3.2 --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu --only-binary=llama-cpp-python --no-cache-dir
```

**Why the version is pinned:** the newest prebuilt CPU wheel at the time (0.3.38) crashed on
startup with Windows error `0xc000001d` (illegal instruction) on the Ryzen 3 3250U, even though
that CPU supports AVX2, FMA and F16C. Version 0.3.2 works. If you see the same error, use the
pinned version. The `--only-binary` flag makes pip fail instead of attempting a slow source
build. If no prebuilt wheel fits your system, install the free "Build Tools for Visual Studio"
(C++ workload) and build from source instead.

```bash
# 4. Download the models (about 3.8 GB in total: use Wi-Fi)
python scripts/download_models.py

# 5. Run everything
python -m qbench run --config config.yaml
```

Open `results/report.md` for the report and `results/summary.png` for the charts.

**Before you run:** open `config.yaml`, check the model file names against the Hugging Face
page for `Qwen/Qwen2.5-1.5B-Instruct-GGUF`, and settle the `rules` section. Do not change the
rules after seeing results.

**For a clean benchmark:** plug in the laptop, set the power mode to Best performance, close
other programs (browsers especially), stop the machine going to sleep, and do not use it while
it runs. Plan on an hour or more on a low-power CPU. Each model's result is saved separately,
so an interrupted run can be resumed with `run-one` for the unfinished model. To keep an earlier
run, rename the `results` folder before starting the next one.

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

## Limitations (read before quoting any number)

- **Two runs, one machine.** Speeds varied between runs by more than the within-run standard
  deviation suggests, and that variation changed the pass/fail verdict. Treat any single
  speed number as approximate.
- **Runs differed in procedure.** Run 1 used separate commands with gaps between models; run 2
  was one continuous run with a different model order. Order and heat are therefore mixed in
  with any speed difference between runs.
- **Small question set.** With 40 questions, one question is 2.5 points. Accuracy differences
  within the reported interval are not evidence of a real quality difference.
- **Easy questions.** General-knowledge multiple choice mostly tests whether a model is badly
  broken, not subtle quality loss. Both top models scored 95%, so the test cannot separate them.
  Heavier compression may look better here than it is on harder tasks.
- **Noisy first-token p95.** With 15 timed runs per model, the p95 is close to the worst run and
  swung widely between runs (for example `q8_0`: 11.5 s, then 2.1 s).
- **One model family, one machine.** Results do not transfer to other models or hardware. The
  laptop has integrated graphics, which reserve part of its RAM (6.0 GB usable).
- **CPU only.** No GPU results. This is not a datacentre-scale benchmark.
- **Approximate tokens.** Each streamed text chunk is counted as one token. This is close but not exact.
- **Memory.** Memory-mapped model files only count once the operating system has loaded those pages.
- **Answer parsing.** A reply that begins with the article "A" is read as option A. The prompt asks for
  a single letter, so this is rare, and `unparsed` counts replies with no letter at all.

## Possible next steps

- Repeat the full run at least five times, in randomised model order with a cool-down pause
  between models, and report the median and range instead of one number.
- Use a larger, harder question set so the top models can be told apart.
- Try other model families and sizes, and other hardware.

## Project layout

```
config.yaml            real benchmark settings and acceptance rules
config.mock.yaml       synthetic settings for tests and CI
data/questions.jsonl