"""Копирует скиллы из skills/ в папки агентов.

  python tools/install_skills.py                     # все скиллы в этот репозиторий
  python tools/install_skills.py kp-bench            # один
  python tools/install_skills.py --global [имя ...]  # в папки пользователя, для всех проектов

В репозитории: Claude Code читает .claude/skills/, Codex, Kimi Code и OpenCode — .agents/skills/.
С --global: ~/.claude/skills (Claude Code), ~/.agents/skills (Codex, Kimi Code),
~/.config/opencode/skills (OpenCode) — пути по docs/agents.md установщика skills 1.10.0.
Пользователям проще `npx skills add nikita98/content-pipeline -g` (skills/_shared/references/setup.md).

Перед копированием обновляет копии общих файлов (tools/sync_shared.py).
Папки evals/ и skills/_shared не копируются.
"""
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
args = sys.argv[1:]
is_global = "--global" in args
names = [a for a in args if a != "--global"]

subprocess.run([sys.executable, str(root / "tools" / "sync_shared.py")], check=True)

if not names:
    names = [p.name for p in sorted((root / "skills").iterdir())
             if (p / "SKILL.md").is_file() and not p.name.startswith("_")]
    if is_global:
        names = [n for n in names if n != "kp-bench"]  # служебный, пользователям не нужен

if is_global:
    home = Path.home()
    dst_roots = [home / ".claude" / "skills", home / ".agents" / "skills", home / ".config" / "opencode" / "skills"]
else:
    dst_roots = [root / ".claude" / "skills", root / ".agents" / "skills"]

for name in names:
    src = root / "skills" / name
    if not (src / "SKILL.md").is_file():
        sys.exit(f"Нет скилла {name}")
    for dst_root in dst_roots:
        dst = dst_root / name
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("evals", "__pycache__", "node_modules"))
    print(f"{name}: " + ", ".join(str(d) for d in dst_roots))
