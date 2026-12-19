"""Manage private output, independently of the skill installation."""

import argparse
import base64
import hashlib
import json
import os
import re
from urllib.parse import urlsplit
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT = Path.home() / "PaperListen"


def private(path):
    path = path.expanduser().resolve()
    if any((x / ".git").exists() for x in [path, *path.parents]) or path.is_relative_to(
        HERE.parents[1] if (HERE.parents[1] / "distribution").is_file() else HERE.parent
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
        validate_metric(item)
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


def validate_metric(item):
    m = item.get("impact")
    if m is None:
        return
    if not item.get("journal", "").strip():
        sys.exit("A JIF requires the journal name.")
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?", str(m["value"])):
        sys.exit("Use the published numeric JIF, including its decimal places.")
    if not re.fullmatch(r"(19|20)[0-9]{2}", str(m["year"])):
        sys.exit("Use the four-digit JIF year.")
    if item.get("demo") and m["source"] == "":
        return
    url = m["source"]
    try:
        u = urlsplit(url)
        valid = (
            url.startswith("https://")
            and u.hostname
            and not u.username
            and "@" not in u.netloc
            and not re.search(r"[\s\\\x00-\x1f]", url)
        )
    except ValueError:
        valid = False
    if not valid:
        sys.exit("Use the public HTTPS page showing the JIF and year.")


def fields(parser):
    parser.add_argument("--title")
    parser.add_argument("--tags", help="Comma-separated tags")
    parser.add_argument("--journal")
    parser.add_argument("--year", type=int, help="Article year")
    parser.add_argument("--jif")
    parser.add_argument("--jif-year")
    parser.add_argument("--jif-source")
    parser.add_argument("--clear-jif", action="store_true")


def metadata(a, old):
    item = dict(old or {})
    for k in ("title", "journal", "year"):
        if getattr(a, k) is not None:
            item[k] = getattr(a, k)
    if not item.get("title", "").strip():
        sys.exit("Supply a title with --title.")
    if a.tags is not None:
        item["tags"] = [x.strip() for x in a.tags.split(",") if x.strip()]
    item.setdefault("tags", [])
    if a.clear_jif or item.get("journal") != (old or {}).get("journal"):
        item.pop("impact", None)
    parts = [a.jif, a.jif_year, a.jif_source]
    if any(x is not None for x in parts):
        if not all(parts) or a.clear_jif:
            sys.exit(
                "Provide --jif, --jif-year and --jif-source together, or --clear-jif."
            )
        item["impact"] = dict(value=a.jif, year=a.jif_year, source=a.jif_source)
    validate_metric(item)
    return item


def store(root, items):
    html = shelf(items)
    atomic(root / "library.json", json.dumps(items, ensure_ascii=False, indent=2))
    atomic(root / "index.html", html)


def run_tool(name, *args):
    subprocess.run(
        [
            "uv",
            "run",
            "--python",
            "3.12",
            "--script",
            str(HERE / (name + ".py")),
            *map(str, args),
        ],
        check=True,
    )


def build_entry(a, root, item, work):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        out = Path(tmp) / "reader.html"
        cmd = [
            sys.executable,
            str(HERE / "build.py"),
            str(a.pdf),
            str(out),
            "--work",
            str(work),
            "--title",
            item["title"],
        ]
        if a.device_voice:
            cmd.append("--device-voice")
        if not a.work:
            cmd.append("--auto-notes")
        subprocess.run(cmd, check=True)
        item["count"] = len(json.loads((work / "article.json").read_text()))
        item["sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
        item["pages"] = len(json.loads((work / "sizes.json").read_text()))
        item["audio"] = "device" if a.device_voice else "Kokoro"
        item["notes"] = "reviewed" if a.work else "auto"
        dest = root / (item["id"] + ".html")
        out.replace(dest)
        print(dest)


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(
        description="Build and maintain a private listening library."
    )
    p.add_argument("--root", type=Path, default=DEFAULT)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("init", help="Create a library or refresh the shelf")
    sub.add_parser("list", help="Show local IDs and titles")
    demo = sub.add_parser(
        "demo", help="Create an original teaching sample in an empty library"
    )
    demo.add_argument("--device-voice", action="store_true")
    verify = sub.add_parser(
        "verify", help="Test an existing reader in a temporary browser"
    )
    verify.add_argument("id", type=check_id)
    m = sub.add_parser(
        "metadata", help="Edit the shelf only, retaining PDF and narration"
    )
    m.add_argument("id", type=check_id)
    fields(m)
    for action in ("add", "update"):
        a = sub.add_parser(action)
        a.add_argument("pdf", type=Path)
        a.add_argument(
            "work", type=Path, nargs="?", help="Optional reviewed extraction and notes"
        )
        a.add_argument("--id", required=True, type=check_id)
        a.add_argument("--device-voice", action="store_true")
        a.add_argument("--update", action="store_true")
        fields(a)
    args = p.parse_args()
    root = private(args.root)
    items = init(root)
    if args.action == "demo":
        if items:
            sys.exit("For a demo, choose a separate empty --root.")
        run_tool("demo", root, *(["--device-voice"] if args.device_voice else []))
    elif args.action == "list":
        for i in items:
            print(i["id"], i["title"])
    elif args.action != "init":
        slug = args.id
        old = next((i for i in items if i["id"] == slug), None)
        if args.action == "add" and not args.update:
            if old or (root / (slug + ".html")).exists():
                sys.exit("ID already exists. Use update explicitly.")
        elif not old:
            sys.exit("ID not found.")
        if args.action == "verify":
            run_tool("verify", root / (slug + ".html"))
            return
        entry = metadata(args, old)
        entry["id"] = slug
        if args.action == "metadata":
            items[items.index(old)] = entry
        else:
            src = hashlib.sha256(args.pdf.read_bytes()).hexdigest()
            if any(i["source"] == src and i["id"] != slug for i in items):
                sys.exit("PDF already registered.")
            if old and old["source"] != src:
                sys.exit(
                    "Different source PDF. Choose a new ID so you keep the previous edition."
                )
            if old and old.get("notes") != "auto" and not args.work:
                sys.exit(
                    "Supply the reviewed work directory to preserve existing study notes."
                )
            entry["source"] = src
            if args.work:
                build_entry(args, root, entry, args.work)
            else:
                with tempfile.TemporaryDirectory(dir=root) as tmp:
                    work = Path(tmp)
                    run_tool("extract", args.pdf, work)
                    if not args.device_voice:
                        run_tool("speak", work)
                    build_entry(args, root, entry, work)
            items = [entry] + [i for i in items if i["id"] != slug]
        store(root, items)
    print(root / "index.html")


if __name__ == "__main__":
    main()
