#!/usr/bin/env python3
"""Copy the optional skills to a user's Codex or Claude skills directory."""

from pathlib import Path
import argparse
import os
import shutil

here = Path(__file__).resolve().parent
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("target", choices=["codex", "claude"])
p.add_argument("--dest", type=Path, help="Override the skills parent directory")
a = p.parse_args()
dest = (
    a.dest or Path.home() / (".agents" if a.target == "codex" else ".claude") / "skills"
)
names = ["paper-listen", "paper-listen-setup", "paper-listen-update"]
locations = (
    [dest]
    if a.dest or a.target == "claude"
    else [dest, Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills"]
)
for location in locations:
    for name in names:
        if (location / name).exists() or (location / name).is_symlink():
            raise SystemExit(
                f"An existing skill was found at {location / name}. Nothing was installed. Move or back up both old skills first."
            )
for name in names:
    files = [
        p.removeprefix("skills/" + name + "/")
        for p in (here / "distribution").read_text().splitlines()
        if p.startswith("skills/" + name + "/")
    ]
    if "SKILL.md" not in files:
        raise SystemExit("Incomplete download")
    for file in files:
        rel = Path(file)
        if rel.is_absolute() or ".." in rel.parts:
            raise SystemExit("Invalid distribution manifest")
        dst = dest / name / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        src = here / "skills" / name / rel
        if name == "paper-listen" and rel.parts[0] in (
            "scripts",
            "assets",
            "paper_listen.py",
        ):
            src = here / "app" / rel
        shutil.copyfile(src, dst)
    print(dest / name)
