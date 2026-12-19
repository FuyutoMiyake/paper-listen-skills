"""Manage private output, independently of the skill installation."""

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT = Path.home() / "PaperListen"


def private(path):
    path = path.expanduser().resolve()
    if any((x / ".git").exists() for x in [path, *path.parents]) or path.is_relative_to(
        HERE.parents[1]
    ):
        raise SystemExit("Choose a directory outside Git and the installed skills.")
    return path


def atomic(path, text):
    with tempfile.NamedTemporaryFile(
        dir=path.parent, mode="w", encoding="utf-8", delete=False
    ) as f:
        f.write(text)
    Path(f.name).replace(path)


def check_id(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,64}", slug) or slug == "index":
        raise SystemExit(
            "Use a lowercase id containing only a-z, 0-9 and hyphens. Avoid index."
        )
    return slug


def shelf(items):
    for item in items:
        check_id(item["id"])
    template = (HERE.parent / "assets" / "shelf.template").read_text()
    script = template.split("<script>")[1].split("</script>")[0]
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    data = json.dumps(items, ensure_ascii=False).replace("<", r"\u003c")
    return template.replace("@@HASH@@", "sha256-" + digest).replace("@@DATA@@", data)


def init(root):
    catalog = root / "library.json"
    if root.exists() and not catalog.exists() and any(root.iterdir()):
        raise SystemExit("Use a new library directory.")
    if not catalog.exists():
        root.mkdir(parents=True, mode=0o700, exist_ok=True)
        atomic(catalog, "[]")
        atomic(root / ".gitignore", "*\n")
    items = json.loads(catalog.read_text())
    atomic(root / "index.html", shelf(items))
    return items


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=DEFAULT)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("init")
    a = sub.add_parser("add")
    a.add_argument("pdf", type=Path)
    a.add_argument("work", type=Path)
    a.add_argument("--id", required=True, type=check_id)
    a.add_argument("--title", required=True)
    a.add_argument("--tags", default="")
    a.add_argument("--device-voice", action="store_true")
    a.add_argument("--update", action="store_true")
    args = p.parse_args()
    root = private(args.root)
    items = init(root)
    if args.action == "add":
        slug = args.id
        dest = root / (slug + ".html")
        old = next((i for i in items if i["id"] == slug), None)
        if args.update != bool(old) or (dest.exists() and not old):
            sys.exit(
                "Existing ID needs --update. A new ID must not specify --update or overwrite files."
            )
        src = hashlib.sha256(args.pdf.read_bytes()).hexdigest()
        if any(i["source"] == src and i["id"] != slug for i in items):
            sys.exit("PDF already registered.")
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            out = Path(tmp) / "reader.html"
            cmd = [
                sys.executable,
                str(HERE / "build.py"),
                str(args.pdf),
                str(out),
                "--work",
                str(args.work),
                "--title",
                args.title,
            ]
            if args.device_voice:
                cmd.append("--device-voice")
            subprocess.run(cmd, check=True)
            entry = dict(
                id=slug,
                title=args.title,
                tags=[x.strip() for x in args.tags.split(",") if x.strip()],
                count=len(json.loads((args.work / "article.json").read_text())),
                source=src,
                sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
            )
            out.replace(dest)
        items = [entry] + [i for i in items if i["id"] != slug]
        atomic(root / "library.json", json.dumps(items, ensure_ascii=False, indent=2))
        atomic(root / "index.html", shelf(items))
        print(dest)
    print(root / "index.html")


if __name__ == "__main__":
    main()
