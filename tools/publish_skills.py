"""Собирает публичный репозиторий kp-skills: скрипты установки и скиллы без evals.

  python tools/publish_skills.py --out ../kp-skills            # kp-video
  python tools/publish_skills.py --out ../kp-skills kp-video   # перечислить скиллы

Копирует tools/public/* в корень --out и skills/<имя>/ в --out/skills/<имя>/ (без evals/, тестов test_*.py и __pycache__/).
Прежние копии этих скиллов в --out заменяются, остальное в --out не трогается. Коммит и пуш — вручную.
Клон не на main — команды установки в setup.md получают его ветку, иначе агент поверх тестовой версии поставит main.
"""
import argparse
import shutil
import subprocess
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
branch = subprocess.run(["git", "-C", str(out), "branch", "--show-current"], capture_output=True, text=True, check=True).stdout.strip()
setup = out / "skills" / "kp-video" / "references" / "setup.md"
if "kp-video" in a.skills and branch and branch != "main":
    raw = "https://raw.githubusercontent.com/nikita98/kp-skills/"
    win, mac = f"irm {raw}main/install.ps1 | iex", f"curl -fsSL {raw}main/install.sh | bash"
    text = setup.read_text(encoding="utf-8")
    if win not in text or mac not in text:
        sys.exit("setup.md: не нашёл команды установки, ветку подставить некуда")
    text = text.replace(win, f"$env:KP_SKILLS_REF='{branch}'; irm {raw}{branch}/install.ps1 | iex")
    text = text.replace(mac, f"curl -fsSL {raw}{branch}/install.sh | KP_SKILLS_REF={branch} bash")
    setup.write_text(text, encoding="utf-8", newline="\n")
    print(f"setup.md: команды установки из ветки {branch}")
