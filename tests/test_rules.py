from qbench.rules import evaluate, recommend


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
