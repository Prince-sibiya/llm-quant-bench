"""Download the model files listed in config.yaml from Hugging Face.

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
