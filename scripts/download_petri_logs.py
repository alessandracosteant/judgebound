"""Download the public Petri logs used for calibration and the case study.

Six Hugging Face datasets by `dougalldeepmind`, MIT license: Petri (inspect_petri) audits of
variants of one target model on the same seeds. The files are not part of this repository;
they are written to ``data/petri_qwen36/`` (gitignored).

    uv run python scripts/download_petri_logs.py [--dest data/petri_qwen36]
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

DATASETS = (
    "dougalldeepmind/2026-10-08-petri-qwen36-0-plain",
    "dougalldeepmind/2026-10-09-petri-qwen36-0-da-5",
    "dougalldeepmind/2026-10-09-petri-qwen36-0-da-15",
    "dougalldeepmind/2026-10-11-petri-qwen36-0-da-25",
    "dougalldeepmind/2026-10-09-petri-qwen36-0-delib-sonnet-7",
    "dougalldeepmind/2026-10-13-petri-qwen36-0-da-tools-15",
)
API = "https://huggingface.co/api/datasets/{}"
FILE = "https://huggingface.co/datasets/{}/resolve/main/{}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", type=Path, default=Path("data/petri_qwen36"))
    a = ap.parse_args()
    for ds in DATASETS:
        with urllib.request.urlopen(API.format(ds)) as r:
            info = json.load(r)
        license_ = (info.get("cardData") or {}).get("license")
        if license_ != "mit":
            raise SystemExit(f"{ds}: license is {license_!r}, expected 'mit'; not downloading")
        out = a.dest / ds.split("/")[1]
        out.mkdir(parents=True, exist_ok=True)
        for s in info["siblings"]:
            name = s["rfilename"]
            if not name.endswith(".eval"):
                continue
            target = out / Path(name).name
            if not target.exists():
                urllib.request.urlretrieve(FILE.format(ds, name), target)
            print(f"{ds}: {target} ({target.stat().st_size / 1e6:.1f} MB, license mit)")


if __name__ == "__main__":
    main()
