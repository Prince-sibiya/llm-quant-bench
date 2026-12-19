"""End-to-end test on the mock backend: measure, save, report."""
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
