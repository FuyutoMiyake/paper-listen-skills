"""Preflight and initialize the library. No deploy or account required."""

import argparse
import shutil
import sys
import subprocess
from pathlib import Path

base = Path(__file__).resolve().parents[2]
reader = base / "paper-listen"
if not (reader / "scripts" / "library.py").is_file():
    reader = base.parent / "app"
p = argparse.ArgumentParser()
p.add_argument("--reader", type=Path, default=reader)
p.add_argument("--root", type=Path, default=Path.home() / "PaperListen")
a = p.parse_args()
sk = a.reader.resolve()
for f in [
    "assets/app.js",
    "assets/vendor.js",
    "assets/wordnet.gz",
    "assets/shelf.template",
    "scripts/library.py",
    "scripts/speak.py",
    "scripts/extract.py",
]:
    if not (sk / f).is_file():
        sys.exit(
            "Install the matching paper-listen skill alongside this one or pass --reader."
        )
if not shutil.which("uv"):
    sys.exit("Install uv first. See https://docs.astral.sh/uv/")
for name in ["curl", "lame", "ffmpeg"]:
    print(name, "found" if shutil.which(name) else "missing")
if not (shutil.which("ffmpeg") or shutil.which("lame")) or not shutil.which("curl"):
    print(
        "Kokoro needs curl and either ffmpeg or lame. Local device voice is also available."
    )
subprocess.run(
    [sys.executable, str(sk / "scripts/library.py"), "--root", str(a.root), "init"],
    check=True,
)
