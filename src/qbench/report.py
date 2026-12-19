"""Aggregate per-model JSON results into a CSV, charts and a Markdown report."""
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
