"""Prepare one isolated Workers project. Never contacts a cloud account."""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

os.umask(0o077)
here = Path(__file__).resolve().parent
base = Path(__file__).resolve().parents[2]
reader = base / "paper-listen"
if not (reader / "scripts" / "library.py").is_file():
    reader = base.parent / "app"
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("out", type=Path)
p.add_argument("--name", required=True)
p.add_argument("--root", type=Path, default=Path.home() / "PaperListen")
p.add_argument("--reader", type=Path, default=reader)
p.add_argument("--approved-id", action="append", default=[])
a = p.parse_args()
if not re.fullmatch("[a-z][a-z0-9-]{1,45}", a.name):
    sys.exit("Invalid Worker name")
sys.path.insert(0, str(a.reader / "scripts"))
sys.dont_write_bytecode = True
from library import private, shelf, check_id

out = private(a.out)
if out.exists():
    sys.exit("Use a new output directory")
root = private(a.root)
if out.is_relative_to(root):
    sys.exit("Keep staging separate from the library")
items = json.loads((root / "library.json").read_text())
by_id = {check_id(i["id"]): i for i in items}
ids = list(dict.fromkeys(a.approved_id))
if not set(ids) <= by_id.keys():
    sys.exit("Unknown ID")
out.mkdir(mode=0o700, parents=True)
assets = out / "assets"
assets.mkdir()
(out / ".gitignore").write_text("*\n")
pages = {}


def stage(name, data):
    size = 12 * 1024 * 1024
    if len(data) > size * 40:
        sys.exit("Edition too large. Use the local copy instead.")
    keys = []
    for i in range(0, len(data), size):
        part = data[i : i + size]
        key = hashlib.sha256(part).hexdigest() + ".bin"
        (assets / key).write_bytes(part)
        keys.append(key)
    pages[name] = keys


for slug in ids:
    file = root / (slug + ".html")
    if file.is_symlink():
        sys.exit("Unexpected symlink")
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() != by_id[slug]["sha256"]:
        sys.exit("Rebuild the selected reader")
    stage(file.name, data)
stage("index.html", shelf([by_id[x] for x in ids]).encode())
for f in ["index.js", "package.json"]:
    shutil.copyfile(here.parent / "worker" / f, out / f)
(out / "pages.json").write_text(json.dumps(pages))
config = dict(
    name=a.name,
    main="index.js",
    compatibility_date="2025-09-01",
    workers_dev=True,
    preview_urls=False,
    assets=dict(
        directory="./assets",
        binding="ASSETS",
        run_worker_first=True,
        html_handling="none",
    ),
)
(out / "wrangler.json").write_text(json.dumps(config, indent=2))
print("Staged only. Selected readers:", len(ids), out)
