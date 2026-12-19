"""Measure one model: load time, quality, speed, peak memory."""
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
