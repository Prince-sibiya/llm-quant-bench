# Benchmark report

- Hardware: AMD64 Family 23 Model 24 Stepping 1, AuthenticAMD, 4 logical CPUs, 6.0 GB RAM
- Platform: Windows-10-10.0.26200-SP0 (Python 3.10.0)
- Run date (UTC): 2026-12-07T02:01:34+00:00

## Results

| Model | File MB | Accuracy | 95% interval | Tokens/s (mean ± sd) | First token p50 / p95 (s) | Peak RAM MB | Load (s) |
|---|---|---|---|---|---|---|---|
| q8_0 | 1807 | 95.0% (38/40) | 83-99% | 2.8 ± 0.6 | 0.21 / 2.06 | 1613 | 5.4 |
| q4_k_m | 1066 | 95.0% (38/40) | 83-99% | 3.4 ± 0.7 | 0.17 / 2.42 | 1066 | 4.4 |
| q2_k | 718 | 77.5% (31/40) | 62-88% | 3.4 ± 0.5 | 0.17 / 4.48 | 770 | 2.6 |

![Summary](summary.png)

![Trade-off](tradeoff.png)

## Acceptance rules

Baseline model: `q8_0`. Thresholds were set before the run.

| Model | quality drop (points) | accuracy % (min) | unparsed answers % (max) | tokens/s (min) | peak RAM MB (max) | p95 first-token s (max) | Overall |
|---|---|---|---|---|---|---|---|
| q8_0 | PASS (0.0 vs 10) | PASS (95.0 vs 60) | PASS (0.0 vs 5) | FAIL (2.8 vs 5) | PASS (1612.5 vs 2048) | PASS (2.1 vs 3) | **FAIL** |
| q4_k_m | PASS (0.0 vs 10) | PASS (95.0 vs 60) | PASS (0.0 vs 5) | FAIL (3.4 vs 5) | PASS (1065.6 vs 2048) | PASS (2.4 vs 3) | **FAIL** |
| q2_k | FAIL (17.5 vs 10) | PASS (77.5 vs 60) | PASS (0.0 vs 5) | FAIL (3.4 vs 5) | PASS (769.6 vs 2048) | FAIL (4.5 vs 3) | **FAIL** |

**Recommended model:** none. No model passed every rule.
(Smallest file that passes all rules.)

## How to read this

- Accuracy comes from a small question set, so the interval is wide. Differences smaller than the interval are not evidence of a real quality gap.
- Tokens/s is measured on generation after the first token, over repeated runs, with warm-up runs discarded.
- Peak RAM is this process's resident memory, sampled every 50 ms. Memory-mapped model files count once their pages are touched.
- Results apply to this machine only.
