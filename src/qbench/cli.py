"""Command line interface.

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
