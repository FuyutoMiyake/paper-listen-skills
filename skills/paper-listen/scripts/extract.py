#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["playwright==1.58.0"]
# ///
"""Extract a draft transcript and its PDF coordinates with the bundled local PDF.js."""

import argparse
import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import make
from playwright.sync_api import sync_playwright, Error


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdf", type=Path)
    cli.add_argument("work", type=Path)
    args = cli.parse_args()
    w = args.work
    if w.exists() and any(w.iterdir()):
        sys.exit("Use a new, empty work directory.")
    w.mkdir(exist_ok=True, parents=True, mode=0o700)
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        html = Path(folder) / "preview.html"
        make(args.pdf, html)
        try:
            b = pw.chromium.launch(channel="chrome", headless=True)
        except Error:
            b = pw.chromium.launch(headless=True)
        page = b.new_page()
        page.on("pageerror", lambda e: print(str(e)[:240], file=sys.stderr))
        page.goto(html.as_uri(), timeout=120000)
        start = time.monotonic()
        while page.evaluate(
            "()=>!['paused','empty','init'].includes(phase)||(!live&&phase==='init'&&!$('toast').textContent)"
        ):
            if time.monotonic() - start > 150:
                sys.exit("Could not load this PDF.")
            page.wait_for_timeout(120)
        rows = page.evaluate("()=>seq")
        dims = page.evaluate("()=>pg.map(p=>[p.w,p.h])")
        b.close()
    if not rows:
        sys.exit(
            "No text detected. Check password protection and whether OCR is necessary."
        )
    for name, data in [("article", rows), ("sizes", dims)]:
        (w / (name + ".json")).write_text(
            json.dumps(data, ensure_ascii=False, indent=1)
        )
    (w / "order").write_text(
        "\n".join(
            f"{i} p{r['r'][0][0]} [{r['s']}] {r['t']}" for i, r in enumerate(rows)
        )
        + "\n"
    )
    (w / "source.sha256").write_text(
        hashlib.sha256(args.pdf.read_bytes()).hexdigest() + "\n"
    )
    print(
        len(dims),
        "pages,",
        len(rows),
        "draft passages. Review order, split points, headers, diagrams, captions and column transitions in",
        w,
    )


if __name__ == "__main__":
    main()
