"""Load and validate config.yaml."""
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
