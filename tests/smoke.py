# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["reportlab>=4.2,<5"]
# ///
"""Run a full synthetic local build in a disposable install, outside Git."""

import argparse
import tempfile
import json
import subprocess
from pathlib import Path
from reportlab.pdfgen import canvas

p = argparse.ArgumentParser()
p.add_argument(
    "--audio", action="store_true", help="Also run Kokoro and check playback"
)
opt = p.parse_args()
project = Path(__file__).resolve().parents[1]


def run(script, *args, reject=False):
    command = [
        "uv",
        "run",
        "--quiet",
        "--python",
        "3.12",
        "--script",
        str(script),
        *map(str, args),
    ]
    result = subprocess.run(command, capture_output=reject)
    if bool(result.returncode) != reject:
        raise SystemExit("Unexpected outcome: " + script.name)


def sample(path):
    c = canvas.Canvas(str(path), invariant=1)
    c.setTitle("Listening example")
    c.setFont("Helvetica-Bold", 18)
    c.drawString(72, 742, "Listening example")
    c.setFont("Helvetica", 12)
    for i, s in enumerate(
        [
            "The library opens at noon.",
            "Visitors can borrow books.",
            "They can read in the garden.",
        ]
    ):
        c.drawString(72, 689 - 23 * i, s)
    c.save()


with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    target = tmp / "installed skills"
    run(project / "install.py", "codex", "--dest", target)
    run(project / "install.py", "codex", "--dest", target, reject=True)
    setup = target / "paper-listen-setup" / "scripts"
    reader = target / "paper-listen" / "scripts"
    source, work, root = tmp / "test.pdf", tmp / "work", tmp / "library"
    run(setup / "setup.py", "--root", root)
    sample(source)
    run(reader / "extract.py", source, work)
    assert len(json.loads((work / "article.json").read_text())) == 3
    (
        work / "notes"
    ).write_text("""0|“The library” is the subject of “opens.”|at noon|at twelve in the afternoon
1|“Can” indicates permission here.|borrow|take temporarily
2|“They” refers to the visitors.|in the garden|outdoors among the plants
""")
    if opt.audio:
        run(reader / "speak.py", work)
    command = [
        reader / "library.py",
        "--root",
        root,
        "add",
        source,
        work,
        "--id",
        "sample",
        "--title",
        "Listening <example>",
        "--tags",
        "garden,test",
    ]
    if not opt.audio:
        command.append("--device-voice")
    run(*command)
    run(*command, reject=True)
    run(*command, "--update")
    run(setup / "setup.py", "--root", root)
    run(reader / "verify.py", root / "sample.html")
    assert "Listening <example>" not in (root / "index.html").read_text()
    for approved in [False, True]:
        out = tmp / str(approved)
        run(
            setup / "cloud.py",
            out,
            "--name",
            "example-listener",
            "--root",
            root,
            *(["--approved-id", "sample"] if approved else []),
        )
        pages = json.loads((out / "pages.json").read_text())
        assert ("sample.html" in pages) == approved
        if approved:
            assert (
                b"".join(
                    (out / "assets" / f).read_bytes() for f in pages["sample.html"]
                )
                == (root / "sample.html").read_bytes()
            )
        else:
            assert len(list((out / "assets").iterdir())) == 1
            assert all(
                b"Listening" not in f.read_bytes() for f in (out / "assets").iterdir()
            )
    print("Smoke test passed.")
