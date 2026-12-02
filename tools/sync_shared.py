"""Копирует общие файлы из skills/_shared/ в скиллы, которым они нужны.

  python tools/sync_shared.py           # скопировать
  python tools/sync_shared.py --check   # только проверить, что копии совпадают с исходником (код 1, если нет)

Скилл ставится отдельной папкой (npx skills, install_skills.py), поэтому общие файлы лежат в каждом
скилле копией. Правим исходник в skills/_shared/, копии в git обновляем этим скриптом.
"""
import filecmp
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
shared = root / "skills" / "_shared"

COMMON = ["references/project.md", "references/formats.md", "references/setup.md"]
SETUP_PAGE = ["scripts/setup_page.py", "assets/setup-page/index.html"]
TARGETS = {
    "kp": COMMON,
    "kp-competitors": COMMON,
    "kp-video": COMMON + SETUP_PAGE,
    "kp-edit": COMMON + SETUP_PAGE,
}

check = "--check" in sys.argv[1:]
stale = []
for skill, files in TARGETS.items():
    for rel in files:
        src, dst = shared / rel, root / "skills" / skill / rel
        if dst.is_file() and filecmp.cmp(src, dst, shallow=False):
            continue
        stale.append(f"{skill}/{rel}")
        if not check:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

if check:
    if stale:
        sys.exit("Устарели копии общих файлов (запусти python tools/sync_shared.py):\n  " + "\n  ".join(stale))
    print("Копии общих файлов совпадают с skills/_shared/")
else:
    print(f"Обновлено копий: {len(stale)}" + ("".join(f"\n  {s}" for s in stale)))
