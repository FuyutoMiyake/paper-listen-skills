#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["kokoro-onnx==0.6.1","numpy==2.3.5","onnxruntime==1.32.0","soundfile==0.14.0"]
# ///
"""Generate per-sentence MP3s from local text. Only download missing model assets."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import numpy as np
import onnxruntime as ort
from kokoro_onnx import Kokoro


def model_file(local, remote, checksum):
    f = Path.home() / ".cache" / "paper-listen" / local
    f.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not f.exists():
        url = (
            "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
            + remote
        )
        with tempfile.NamedTemporaryFile(dir=f.parent, delete=False) as temp:
            p = Path(temp.name)
        try:
            subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--retry",
                    "2",
                    "-sS",
                    url,
                    "-o",
                    str(p),
                ],
                check=True,
            )
            if hashlib.sha256(p.read_bytes()).hexdigest() != checksum:
                raise ValueError("Downloaded model checksum failure")
            p.replace(f)
        finally:
            p.unlink(missing_ok=True)
    if hashlib.sha256(f.read_bytes()).hexdigest() != checksum:
        raise ValueError("Model checksum failure: " + str(f))
    return str(f)


def speech(row):
    if row.get("spoken"):
        return row["spoken"].strip()
    t = row["t"]
    for word, repl in [
        ("e.g.", "for example"),
        ("i.e.", "that is"),
        ("Fig. ", "Figure "),
        ("Figs. ", "Figures "),
    ]:
        t = t.replace(word, repl)
    return re.sub(r"\s+", " ", t).strip()


def encode(samples, sr):
    raw = (np.clip(samples * 0.88, -1, 1) * 32767).astype("<i2").tobytes()
    if shutil.which("lame"):
        cmd = [
            "lame",
            "--silent",
            "-r",
            "-s",
            str(sr / 1000),
            "-m",
            "m",
            "-b",
            "64",
            "-",
            "-",
        ]
    else:
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "s16le",
            "-ar",
            str(sr),
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "64k",
            "-f",
            "mp3",
            "pipe:1",
        ]
    return subprocess.run(cmd, input=raw, capture_output=True, check=True).stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument(
        "--only", type=int, nargs="+", help="Zero-based IDs, space-separated"
    )
    a = p.parse_args()
    w = a.work
    rows = json.loads((w / "article.json").read_text())
    folder = w / "voice"
    folder.mkdir(exist_ok=True)
    if not (shutil.which("lame") or shutil.which("ffmpeg")):
        raise SystemExit("Install lame or ffmpeg for MP3 encoding.")
    model = model_file(
        "kokoro.onnx",
        "kokoro-v1.0.int8.onnx",
        "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    )
    voices = model_file(
        "voices-v1.0.bin",
        "voices-v1.0.bin",
        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    )
    ops = ort.SessionOptions()
    ops.intra_op_num_threads = 3
    ops.inter_op_num_threads = 1
    ops.log_severity_level = 3
    session = ort.InferenceSession(
        model, sess_options=ops, providers=["CPUExecutionProvider"]
    )
    k = Kokoro.from_session(session, voices)
    for i in a.only or range(len(rows)):
        row = rows[i]
        t = speech(row)
        if not t:
            raise ValueError(f"Empty speech at {i}")
        stamp = hashlib.sha256(
            json.dumps([row["t"], row.get("spoken")], ensure_ascii=False).encode()
        ).hexdigest()
        f = folder / f"{i:03d}.mp3"
        mark = f.with_suffix(".sha256")
        if (
            mark.exists()
            and mark.read_text() == stamp
            and f.exists()
            and f.stat().st_size > 900
        ):
            continue
        v, sr = k.create(t, voice="af_heart", speed=0.97, lang="en-us")
        if len(v) < sr * 0.32 or not np.isfinite(v).all() or np.abs(v).max() < 0.01:
            raise ValueError(f"Invalid audio at {i}")
        data = encode(v, sr)
        tmp = f.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(f)
        mark.write_text(stamp)
        print(f"{i:03d} {len(v) / sr:.2f}s", flush=True)


if __name__ == "__main__":
    main()
