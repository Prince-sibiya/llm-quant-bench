"""Pass/fail acceptance rules.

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
