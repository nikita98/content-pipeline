"""Собирает публичный репозиторий kp-skills: скрипты установки и скиллы без evals.

  python tools/publish_skills.py --out ../kp-skills            # kp-video
  python tools/publish_skills.py --out ../kp-skills kp-video   # перечислить скиллы

Копирует tools/public/* в корень --out и skills/<имя>/ в --out/skills/<имя>/ (без evals/, тестов test_*.py и __pycache__/).
Прежние копии этих скиллов в --out заменяются, остальное в --out не трогается. Коммит и пуш — вручную.
"""
import argparse
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", required=True, help="папка клона публичного репозитория")
ap.add_argument("skills", nargs="*", default=["kp-video"])
a = ap.parse_args()
out = Path(a.out)
if not (out / ".git").exists():
    sys.exit(f"{out} — не клон git-репозитория")
for f in (root / "tools" / "public").iterdir():
    shutil.copy2(f, out / f.name)
    print(f"{f.name}")
for name in a.skills:
    src = root / "skills" / name
    if not (src / "SKILL.md").is_file():
        sys.exit(f"нет скилла {name}")
    dst = out / "skills" / name
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("evals", "__pycache__", "*.pyc", "node_modules", "test_*.py"))
    print(f"skills/{name}")
