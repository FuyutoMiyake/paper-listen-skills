"""Rebuild bundled public dependencies inside a fresh npm workspace."""

import gzip
import json
import subprocess
import tempfile
from pathlib import Path

dest = Path(__file__).resolve().parents[1] / "skills" / "paper-listen" / "assets"
packages = {
    "pdfjs-dist": "5.4.624",
    "wink-nlp": "2.4.0",
    "wink-eng-lite-web-model": "1.8.1",
    "wordnet-db": "3.1.14",
}
with tempfile.TemporaryDirectory() as tmp:
    cwd = Path(tmp)
    (cwd / "package.json").write_text('{"private":true}')
    subprocess.run(
        [
            "npm",
            "install",
            "--ignore-scripts",
            "--no-audit",
            "--no-fund",
            "esbuild@0.28.2",
            *[f"{n}@{v}" for n, v in packages.items()],
        ],
        cwd=cwd,
        check=True,
    )
    (cwd / "entry.js").write_text("""import * as pdf from 'pdfjs-dist/build/pdf.mjs';
import {WorkerMessageHandler} from 'pdfjs-dist/build/pdf.worker.mjs';
import wink from 'wink-nlp';
import model from 'wink-eng-lite-web-model';
window.pdfjsWorker={WorkerMessageHandler};
window.PDFJS=pdf;
window.initGrammar=()=>wink(model);""")
    subprocess.run(
        [
            "node_modules/.bin/esbuild",
            "entry.js",
            "--bundle",
            "--minify",
            "--format=iife",
            "--legal-comments=inline",
            "--define:import.meta.url=location.href",
            "--outfile=vendor.js",
        ],
        cwd=cwd,
        check=True,
    )
    deps = cwd / "node_modules"
    d = deps / "wordnet-db" / "dict"
    notices = [
        f"{k} {v}\n" + (deps / k / "LICENSE").read_text() for k, v in packages.items()
    ]
    notices.append(
        "WordNet 3.1. Selected definitions restructured and compressed.\n"
        + "".join((d / "data.noun").read_text().splitlines(True)[:29])
    )
    result = {}
    for ext, pos in [
        ("noun", "NOUN"),
        ("verb", "VERB"),
        ("adj", "ADJ"),
        ("adv", "ADV"),
    ]:
        defs = {}
        for line in (d / f"data.{ext}").read_text().splitlines():
            if line[:1].isdigit():
                defs[line.split()[0]] = line.partition("|")[2].split('; "')[0].strip()
        for line in (d / f"index.{ext}").read_text().splitlines():
            if not line or line.startswith(" "):
                continue
            word, _, count, *tail = line.split()
            if "_" in word:
                continue
            meanings = [defs[i] for i in tail[-int(count) :][:2] if i in defs]
            if meanings:
                result.setdefault(word, {})[pos] = meanings
    assert len(result) > 50000
    (dest / "vendor.js").write_bytes((cwd / "vendor.js").read_bytes())
    (dest / "licenses").write_text(
        "\n".join(i.rstrip() for i in "\n\n".join(notices).splitlines()).rstrip() + "\n"
    )
    (dest / "wordnet.gz").write_bytes(
        gzip.compress(
            json.dumps(result, sort_keys=True, separators=(",", ":")).encode(), mtime=0
        )
    )
