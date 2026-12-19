#!/usr/bin/env python3
"""Pack a PDF plus sentence rectangles, notes and optional local MP3s into a standalone HTML."""

import argparse
import base64
import hashlib
import json
import sys
import re
import math
from pathlib import Path

A = Path(__file__).resolve().parents[1] / "assets"


def b64(data):
    return base64.b64encode(data).decode("ascii")


def make(
    pdf,
    out,
    title=None,
    rows=None,
    info=None,
):
    if pdf.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("PDF exceeds the 64 MiB input limit")
    data = pdf.read_bytes()
    if b"%PDF-" not in data[:1024]:
        raise ValueError("PDF signature missing")
    if out.suffix.lower() != ".html":
        raise ValueError("Use an HTML output path")
    ui = A
    js = (ui / "app.js").read_text()
    if rows:
        rows = [
            {k: v for k, v in row.items() if k in ("t", "r", "s", "kind", "note", "a")}
            for row in rows
        ]
    book = dict(
        pdf=b64(data),
        title=title or pdf.stem,
        id=hashlib.sha256(data).hexdigest(),
        chunks=rows,
        info=info,
        enhanced=bool(rows and all(a.get("note") and a.get("a") for a in rows)),
    )

    def safe(s):
        return re.sub("(?i)</script", lambda m: "<\\/script", s)

    payload = json.dumps(
        book, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).replace("<", "\\u003c")
    meta = "Paper Listen · Local listening edition. The original PDF is embedded unchanged. English study notes are separate from the article.\nSynthetic speech: Kokoro 82M / kokoro-onnx · af_heart. https://huggingface.co/hexgrad/Kokoro-82M\n\n"
    if rows and not rows[0].get("a"):
        meta = "Paper Listen · Local device voice. Original PDF embedded.\n\n"
    parts = {
        "CSS": (ui / "style.css").read_text(),
        "JS": safe(js),
        "EDITION": payload,
        "LEX": b64((A / "wordnet.gz").read_bytes()),
        "CREDITS": safe(meta + (A / "licenses").read_text()),
        "VENDOR": safe((A / "vendor.js").read_text()),
    }
    parts["POLICY"] = " ".join(
        "'sha256-" + b64(hashlib.sha256(parts[key].encode()).digest()) + "'"
        for key in ["VENDOR", "JS"]
    )
    html = re.sub(
        r"@@([A-Z]+)@@", lambda m: parts[m[1]], (ui / "shell.html").read_text()
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        f.write(html)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("pdf", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--info")
    p.add_argument("--title")
    p.add_argument("--auto-notes", action="store_true")
    p.add_argument("--device-voice", action="store_true")
    if not __debug__:
        raise SystemExit("Run without -O for validation.")
    a = p.parse_args()
    w = a.work
    rows = json.loads((w / "article.json").read_text())
    if not rows:
        sys.exit("No sentences.")
    if (w / "source.sha256").read_text().strip() != hashlib.sha256(
        a.pdf.read_bytes()
    ).hexdigest():
        sys.exit("Source PDF mismatch")
    sizes = (
        json.loads((w / "sizes.json").read_text())
        if (w / "sizes.json").exists()
        else None
    )
    seen = set()
    lines = [] if a.auto_notes else (w / "notes").read_text().splitlines()
    for line in lines:
        if not line.strip():
            continue
        stem, *note = [s.strip() for s in line.split("|")]
        i = int(stem)
        assert (
            0 <= i < len(rows)
            and i not in seen
            and len(note) >= 3
            and len(note) % 2 == 1
            and all(note)
        ), line
        seen.add(i)
        row = rows[i]
        row["note"] = note
    assert a.auto_notes or len(seen) == len(rows), sorted(set(range(len(rows))) - seen)
    for i, row in enumerate(rows):
        if a.auto_notes:
            row.pop("note", None)
        row.pop("a", None)
        assert row["t"].strip() and row["r"], i
        for box in row["r"]:
            assert len(box) == 5 and all(math.isfinite(v) for v in box), i
            n, x, y, x2, y2 = box
            assert isinstance(n, int) and n >= 1 and x2 > x and y2 > y, (i, box)
            if sizes:
                width, height = sizes[n - 1]
                assert x >= -3 and y >= -3 and x2 <= width + 3 and y2 <= height + 3, (
                    i,
                    box,
                )
        if not a.device_voice:
            stamp = hashlib.sha256(
                json.dumps([row["t"], row.get("spoken")], ensure_ascii=False).encode()
            ).hexdigest()
            mark = w / "voice" / ("%03d.sha256" % i)
            if not mark.exists() or mark.read_text() != stamp:
                sys.exit(f"Missing or outdated audio at {i}. Run speak.py again.")
            audio = (w / "voice" / ("%03d.mp3" % i)).read_bytes()
            assert len(audio) > 900, i
            row["a"] = b64(audio)
        if a.device_voice:
            row.pop("spoken", None)
    make(
        a.pdf,
        a.out,
        a.title,
        rows,
        a.info
        or "The original PDF is embedded unchanged. Check reading order and study notes against the source.",
    )
    print(len(rows), "passages", a.out, a.out.stat().st_size)


if __name__ == "__main__":
    main()
