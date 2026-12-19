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
    assert (target / "paper-listen-update" / "SKILL.md").is_file()
    cli = target / "paper-listen" / "paper_listen.py"
    saved = (root / "sample.html").read_bytes()
    meta = [cli, "--root", root, "metadata", "sample"]
    run(*meta, "--journal", "Demo Journal", "--year", "2026")
    run(*meta, "--jif", "3.4", reject=True)
    metrics = ["--jif", "3.4", "--jif-year", "2024", "--jif-source"]
    run(*meta, *metrics, "http://example.org/jif", reject=True)
    run(*meta, *metrics, "https://example.org/jif")
    assert saved == (root / "sample.html").read_bytes()
    run(*command, "--update")
    row = json.loads((root / "library.json").read_text())[0]
    assert row["impact"] == {
        "value": "3.4",
        "year": "2024",
        "source": "https://example.org/jif",
    }
    assert row["year"] == 2026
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
            assert b"https://example.org/jif" in b"".join(
                (out / "assets" / f).read_bytes() for f in pages["index.html"]
            )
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
    run(*meta, "--clear-jif")
    assert "impact" not in json.loads((root / "library.json").read_text())[0]
    run(*meta, *metrics, "https://example.org/jif")
    run(*meta, "--journal", "Corrected Journal")
    assert "impact" not in json.loads((root / "library.json").read_text())[0]
    # Run the code-only path outside the installed skills.
    plain = tmp / "plain"
    direct = [project / "app" / "paper_listen.py", "--root", plain]
    args = [source, "--id", "plain", "--title", "Test paper", "--device-voice"]
    run(*direct, "add", *args)
    run(*direct, "update", *args)
    run(*direct, "verify", "plain")
    print("Standalone import, update and JIF checks passed.")
