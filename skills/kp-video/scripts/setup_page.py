#!/usr/bin/env python3
"""Settings page for a kp-video project: style, avatar layout, captions, brand kit, rhythm, tone.

  prepare  copy assets/setup-page/index.html to <project>/setup/ and write options.json
           (palettes and font pairs, the hook for the preview, current choice from brand.json/brief.md)
  apply    write the choice (JSON from the page's "Готово" button) into brand.json and brief.md

  python setup_page.py prepare --project <dir> [--hook "Текст хука"] [--hand "подпись"]
  python -m http.server 8770 --directory <dir>/setup      # then open http://localhost:8770
  python setup_page.py apply --project <dir> --settings settings.json   (or --settings - for stdin)

Reading the choice: in the agent's browser — text of #kp-settings (data-ready="1") or
window.kpSettings after the user pressed "Готово"; in the user's own browser — the user copies it to chat.
Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "assets" / "setup-page" / "index.html"

PALETTES = [
    {"id": "wine", "name": "Бордо", "colors": {"bg": "#171315", "primary": "#450D20", "secondary": "#79253F", "light": "#F3E8DC", "accent": "#FF496C"}},
    {"id": "navy", "name": "Ночной синий", "colors": {"bg": "#0F1B2D", "primary": "#1E3A5F", "secondary": "#3D6A99", "light": "#F4F1EA", "accent": "#FFB800"}},
    {"id": "paper", "name": "Светлый", "colors": {"bg": "#F4F0E8", "primary": "#E6DDCC", "secondary": "#C9BFAE", "light": "#1C1C1C", "accent": "#E4572E"}},
    {"id": "graphite", "name": "Графит", "colors": {"bg": "#121212", "primary": "#262626", "secondary": "#3A3A3A", "light": "#F2F2F2", "accent": "#2EE6A6"}},
]
# Cyrillic checked (references/montage.md, «Шрифты»).
FONT_PAIRS = [
    {"id": "oswald", "name": "Oswald + Caveat", "fonts": {"display": "Oswald", "hand": "Caveat", "body": "Montserrat", "mono": "JetBrains Mono"}},
    {"id": "unbounded", "name": "Unbounded + Marck Script", "fonts": {"display": "Unbounded", "hand": "Marck Script", "body": "Manrope", "mono": "JetBrains Mono"}},
    {"id": "russo", "name": "Russo One + Bad Script", "fonts": {"display": "Russo One", "hand": "Bad Script", "body": "Golos Text", "mono": "IBM Plex Mono"}},
    {"id": "yanone", "name": "Yanone Kaffeesatz + Neucha", "fonts": {"display": "Yanone Kaffeesatz", "hand": "Neucha", "body": "Onest", "mono": "JetBrains Mono"}},
]
ROLES = ("bg", "primary", "secondary", "light", "accent")
BRIEF_KEYS = {"tone": "Обращение", "cta": "CTA", "retention": "Правила удержания", "rhythm": "Ритм монтажа",
              "avatar_share": "Аватар на экране", "remotion_skills": "Скиллы Remotion", "style_words": "Стиль"}
STYLE_DEFAULT = "по умолчанию — эталон (раздел 9) и приёмы конкурентов"


def die(msg: str) -> None:
    print(f"ОШИБКА: {msg}", file=sys.stderr)
    sys.exit(1)


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}


def brief_value(text: str, label: str) -> str | None:
    m = re.search(rf"^[-*]?\s*{re.escape(label)}\s*:\s*(.+)$", text, re.M)
    return m.group(1).strip() if m else None


def current_from_project(project: Path, palettes: list, pairs: list) -> dict | None:
    brand = read_json(project / "brand.json")
    brief = (project / "brief.md").read_text(encoding="utf-8") if (project / "brief.md").exists() else ""
    if not brand and not brief:
        return None
    kit = brand.get("kit", {})
    cur: dict = {"style": {}, "delivery": {}, "captions": {}, "kit": {}, "brief": {}}
    if brand.get("palette"):
        cur["style"]["palette_id"] = next((p["id"] for p in palettes if p["colors"] == brand["palette"]), "brand")
    if brand.get("fonts"):
        cur["style"]["fonts_id"] = next((p["id"] for p in pairs if p["fonts"] == brand["fonts"]), "brand")
    if kit.get("avatar", {}).get("layout"):
        cur["delivery"]["avatar_layout"] = kit["avatar"]["layout"]
    c = kit.get("captions", {})
    if c:
        cur["captions"] = {k: v for k, v in {
            "enabled": c.get("enabled"), "size": c.get("size"), "uppercase": c.get("uppercase"),
            "highlight": None if "highlight" not in c else c.get("highlight") != c.get("color", "light"),
            "mode": None if "combine_ms" not in c else ("word" if c["combine_ms"] == 0 else "phrase"),
        }.items() if v is not None}
    for sec in ("author_tag", "transition", "intro", "outro"):
        if sec in kit:
            cur["kit"][sec] = {k: kit[sec][k] for k in ("enabled", "name", "role", "title") if k in kit[sec]}
    share = brief_value(brief, BRIEF_KEYS["avatar_share"])
    if share and re.match(r"\d+", share):
        cur["delivery"]["avatar_share"] = int(re.match(r"\d+", share).group())
    for key in ("tone", "cta", "rhythm"):
        v = brief_value(brief, BRIEF_KEYS[key])
        if v and key == "tone":
            cur["brief"]["tone"] = "вы" if "«вы»" in v or v.strip().lower() == "вы" else "ты"
        elif v and key == "cta":
            cur["brief"]["cta"] = "нет" if re.match(r"(нет|не\s|без)", v.strip().lower()) else v
        elif v:
            cur["brief"][key] = v
    sw = brief_value(brief, BRIEF_KEYS["style_words"])
    if sw and not sw.startswith("по умолчанию"):
        cur["brief"]["style_words"] = sw
    rs = brief_value(brief, BRIEF_KEYS["remotion_skills"])
    if rs:
        cur["brief"]["remotion_skills"] = rs.lower().startswith("да")
    ret = brief_value(brief, BRIEF_KEYS["retention"])
    if ret:
        cur["brief"]["retention"] = ret.lower().startswith("да")
    return cur


def cmd_prepare(a) -> None:
    project = Path(a.project)
    if not project.is_dir():
        die(f"нет папки проекта {project}")
    if not PAGE.exists():
        die(f"нет страницы {PAGE}")
    out = project / "setup"
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PAGE, out / "index.html")
    palettes = [dict(p) for p in PALETTES]
    pairs = [dict(p) for p in FONT_PAIRS]
    brand = read_json(project / "brand.json")
    if brand.get("palette") and all(r in brand["palette"] for r in ROLES) and not any(p["colors"] == brand["palette"] for p in palettes):
        palettes.insert(0, {"id": "brand", "name": "Текущая (brand.json)", "colors": {r: brand["palette"][r] for r in ROLES}})
    if brand.get("fonts") and not any(p["fonts"] == brand["fonts"] for p in pairs):
        f = brand["fonts"]
        pairs.insert(0, {"id": "brand", "name": f"{f.get('display')} + {f.get('hand')} (brand.json)", "fonts": f})
    opts = {"project": project.name, "hook": a.hook, "hand": a.hand, "sample_caption": a.caption,
            "palettes": palettes, "font_pairs": pairs,
            "current": current_from_project(project, palettes, pairs)}
    (out / "options.json").write_text(json.dumps(opts, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Страница: {out / 'index.html'}")
    print(f"Открыть: python -m http.server {a.port} --directory \"{out}\"  →  http://localhost:{a.port}")


def cmd_apply(a) -> None:
    project = Path(a.project)
    raw = sys.stdin.read() if a.settings == "-" else Path(a.settings).read_text(encoding="utf-8-sig")
    try:
        s = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
    except json.JSONDecodeError as e:
        die(f"не JSON: {e}")
    if s.get("kp_settings") != 1:
        die("это не вывод страницы настроек (нет kp_settings: 1)")
    bp = project / "brand.json"
    brand = read_json(bp)
    st = s.get("style", {})
    if st.get("palette"):
        brand["palette"] = {r: st["palette"][r] for r in ROLES}
        brand["accent_approved"] = True
    if st.get("fonts"):
        brand["fonts"] = st["fonts"]
        brand["fonts_checked"] = {"cyrillic": True, "license": "OFL, Google Fonts"}
    kit = brand.setdefault("kit", {})
    c = s.get("captions", {})
    cap = kit.setdefault("captions", {})
    cap.update({"enabled": c.get("enabled", True), "size": c.get("size", 84), "uppercase": c.get("uppercase", True),
                "highlight": "accent" if c.get("highlight", True) else cap.get("color", "light"),
                "combine_ms": 0 if c.get("mode") == "word" else 800})
    k = s.get("kit", {})
    at = k.get("author_tag", {})
    kit.setdefault("author_tag", {}).update({"enabled": bool(at.get("enabled")), "name": at.get("name", ""), "role": at.get("role", "")})
    kit.setdefault("transition", {})["enabled"] = bool(k.get("transition", {}).get("enabled", True))
    kit.setdefault("intro", {})["enabled"] = bool(k.get("intro", {}).get("enabled"))
    outro = k.get("outro", {})
    kit.setdefault("outro", {}).update({"enabled": bool(outro.get("enabled")), "title": outro.get("title", "")})
    d = s.get("delivery", {})
    if d.get("avatar_layout"):
        kit.setdefault("avatar", {})["layout"] = d["avatar_layout"]
    bp.write_text(json.dumps(brand, ensure_ascii=False, indent=1), encoding="utf-8")

    b = s.get("brief", {})
    values = {"tone": f"на «{b.get('tone', 'ты')}»", "cta": b.get("cta", "нет"),
              "retention": "да" if b.get("retention") else "нет", "rhythm": b.get("rhythm", "обычный"),
              "avatar_share": f"{d.get('avatar_share', 30)}% экранного времени" if d.get("avatar_layout") != "hidden" else "нет, ролик без аватара",
              "remotion_skills": "да" if b.get("remotion_skills") else "нет",
              "style_words": (b.get("style_words") or "").strip() or STYLE_DEFAULT}
    brp = project / "brief.md"
    text = brp.read_text(encoding="utf-8") if brp.exists() else f"# Бриф: {project.name}\n"
    for key, val in values.items():
        label = BRIEF_KEYS[key]
        line = f"- {label}: {val}"
        if re.search(rf"^[-*]?\s*{re.escape(label)}\s*:", text, re.M):
            text = re.sub(rf"^[-*]?\s*{re.escape(label)}\s*:.*$", line, text, count=1, flags=re.M)
        else:
            text = text.rstrip("\n") + "\n" + line + "\n"
    brp.write_text(text, encoding="utf-8")
    (project / "setup").mkdir(exist_ok=True)
    (project / "setup" / "settings.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Записано: {bp}, {brp}, {project / 'setup' / 'settings.json'}")
    for key, val in values.items():
        print(f"  {BRIEF_KEYS[key]}: {val}")


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--project", required=True)
    p.add_argument("--hook", default="Рилс есть, заявок нет.", help="текст хука для превью")
    p.add_argument("--hand", default="проверь шапку", help="рукописная подпись для превью")
    p.add_argument("--caption", default="чем ты можешь помочь", help="пример субтитров для превью")
    p.add_argument("--port", type=int, default=8770)
    p.set_defaults(fn=cmd_prepare)
    p = sub.add_parser("apply")
    p.add_argument("--project", required=True)
    p.add_argument("--settings", required=True, help="файл с JSON страницы или - (stdin)")
    p.set_defaults(fn=cmd_apply)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
