#!/usr/bin/env python3
"""Transcribe voice messages and videos of the expert into text (Russian) with faster-whisper.

Used to collect samples of the expert's voice for voice.md (references/additions.md, section 5).
Input: audio or video files (ogg/opus from Telegram, m4a, mp3, wav, mp4, mov, webm ...).
Output: <out>/<file stem>.txt, one file per input; existing outputs are skipped unless --force.

Needs ffmpeg in PATH and faster-whisper (python -m pip install faster-whisper).
The model is downloaded on the first run (small ~0.5 GB, large-v3-turbo ~1.6 GB).

Examples (Windows: python, macOS: python3):
  python transcribe.py --in voice/sources/voice_01.ogg --out voice/sources
  python transcribe.py --in voice/sources --out voice/sources --model large-v3-turbo
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

MEDIA = {".ogg", ".oga", ".opus", ".m4a", ".mp3", ".wav", ".aac", ".flac", ".amr",
         ".mp4", ".mov", ".webm", ".mkv", ".m4v"}
SR = 16000


def die(msg: str, code: int = 1) -> None:
    print(msg, file=sys.stderr)
    sys.exit(code)


def load_samples(path: Path):
    """Decode any media file with ffmpeg to 16 kHz mono float32 (avoids PyAV issues in faster-whisper)."""
    import numpy as np  # installed with faster-whisper
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path),
           "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    try:
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    except FileNotFoundError:
        die("ffmpeg not found: install it (references/setup.md) and check `ffmpeg -version`")
    except subprocess.CalledProcessError as e:
        raise RuntimeError("ffmpeg could not read the file: " + e.stderr.decode("utf-8", "replace").strip())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def main() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True, help="file or folder with audio/video files")
    ap.add_argument("--out", required=True, help="folder for .txt files")
    ap.add_argument("--model", default="small",
                    help="faster-whisper model: small (fast, default), medium, large-v3-turbo (better, slower)")
    ap.add_argument("--language", default="ru")
    ap.add_argument("--device", default="cpu", help="cpu or cuda")
    ap.add_argument("--force", action="store_true", help="overwrite existing .txt")
    a = ap.parse_args()

    src = Path(a.inp)
    if src.is_dir():
        files = sorted(p for p in src.iterdir() if p.suffix.lower() in MEDIA)
    elif src.is_file():
        files = [src]
    else:
        die("not found: %s" % src)
    if not files:
        die("no audio or video files in %s (%s)" % (src, ", ".join(sorted(MEDIA))))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    todo = [f for f in files if a.force or not (out / (f.stem + ".txt")).exists()]
    if not todo:
        print("all files already transcribed (use --force to redo)")
        return

    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        die("faster-whisper is not installed: python -m pip install faster-whisper "
            "(or ask the user to send the text instead)", 2)
    compute = "int8" if a.device == "cpu" else "float16"
    print("loading model %s (first run downloads it)..." % a.model, file=sys.stderr)
    model = WhisperModel(a.model, device=a.device, compute_type=compute)

    failed = 0
    for f in todo:
        t0 = time.time()
        try:
            audio = load_samples(f)
            segs, _ = model.transcribe(audio, language=a.language, vad_filter=True)
            text = " ".join(s.text.strip() for s in segs).strip()
        except Exception as e:  # keep going with other files
            failed += 1
            print("FAILED %s: %s" % (f.name, e), file=sys.stderr)
            continue
        dst = out / (f.stem + ".txt")
        dst.write_text(text + "\n", encoding="utf-8")
        print("%s -> %s (%.0f s audio, %.0f s, %d chars)" % (
            f.name, dst, len(audio) / SR, time.time() - t0, len(text)))
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
