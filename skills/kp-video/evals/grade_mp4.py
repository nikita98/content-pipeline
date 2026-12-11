#!/usr/bin/env python3
"""Programmatic grading of finished videos in an eval workspace: every out/final_vN.mp4 of a video folder is checked
by scripts/check_final.py (file, loudness, shares, lip sync). Complements the llm graders, which only read the trace.

  python skills/kp-video/evals/grade_mp4.py --workspace <run dir> [--out grading_mp4.json] [--require]

Output (skill-creator grading format): {"expectations": [{"text", "passed", "evidence"}], "summary": {...}}.
--require: a workspace without any final video fails (for cases that must end with a render, e.g. final-video).
Exit 0 if all passed, 4 otherwise. Python 3.10+, ffmpeg; mediapipe for lip sync (otherwise only a warning).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

CHECK = Path(__file__).resolve().parent.parent / "scripts" / "check_final.py"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--require", action="store_true")
    a = ap.parse_args()
    folders = sorted({p.parent.parent for p in a.workspace.rglob("out/final_v*.mp4") if "node_modules" not in p.parts})
    exp = []
    if not folders:
        exp.append({"text": "В рабочей папке есть готовый ролик out/final_vN.mp4", "passed": not a.require,
                    "evidence": "готовых роликов нет" + ("" if a.require else " — для этого кейса не обязательно")})
    for f in folders:
        r = subprocess.run([sys.executable, str(CHECK), "--folder", str(f), "--json"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        rel = f.relative_to(a.workspace)
        try:
            res = json.loads(r.stdout)
        except ValueError:
            exp.append({"text": f"{rel}: ролик проходит check_final.py", "passed": False,
                        "evidence": (r.stderr or r.stdout).strip()[-400:]})
            continue
        qa = res.get("qa", {})
        exp.append({"text": f"{rel}: файл 1080×1920, H.264/AAC, 30 fps, длительность 5–90 с",
                    "passed": not any(x.split(":")[0] in ("duration", "resolution", "fps", "video_codec", "audio_codec")
                                      for x in res["failures"]),
                    "evidence": {k: qa.get(k) for k in ("duration", "resolution", "fps", "video_codec", "audio_codec")}})
        exp.append({"text": f"{rel}: громкость −14 LUFS ±1, пики ≤ −1 dBTP",
                    "passed": not any(x.startswith(("loudness_i", "true_peak")) for x in res["failures"]),
                    "evidence": {k: qa.get(k) for k in ("loudness_i", "true_peak")}})
        exp.append({"text": f"{rel}: доли экранного времени сходятся с целями режима",
                    "passed": not any(x.startswith("доли") for x in res["failures"]),
                    "evidence": res.get("shares")})
        exp.append({"text": f"{rel}: губы аватара не сдвинуты относительно звука, клипы аватара нужной длины",
                    "passed": not any(x.startswith(("губы", "avatar_")) for x in res["failures"]),
                    "evidence": res.get("lipsync") or "сцен с аватаром HeyGen нет"})
        if res["warnings"]:
            exp.append({"text": f"{rel}: предупреждения check_final.py (не влияют на оценку)", "passed": True,
                        "evidence": res["warnings"]})
    passed = sum(e["passed"] for e in exp)
    out = {"expectations": exp, "summary": {"passed": passed, "failed": len(exp) - passed, "total": len(exp),
                                            "pass_rate": round(passed / len(exp), 2) if exp else 1.0}}
    text = json.dumps(out, ensure_ascii=False, indent=1)
    if a.out:
        a.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if passed == len(exp) else 4


if __name__ == "__main__":
    sys.exit(main())
