#!/usr/bin/env python3
"""API keys of kp-video: one file per computer, read by heygen.py, competitors.py and stock.py.

The user enters keys on the settings page (setup_page.py serve, section «Ключи сервисов»), so keys
never pass through the chat. Values are never printed: status shows only "set / not set" and the
result of a check request.

File: Windows %APPDATA%\\kp-video\\keys.env, macOS/Linux ~/.config/kp-video/keys.env
(override: KP_KEYS_FILE). Format: NAME=value, one per line. Environment variables and .env files
of the project win over this file.

  python kpkeys.py status            which keys are set (values are not shown)
  python kpkeys.py check [NAME ...]  check keys with a free request (YouTube: 1 quota unit)
  python kpkeys.py path              where the file is

Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "kp-video-keys/1.0"

# name -> what the page shows. Links and steps — references/setup.md.
KEYS = [
    {"name": "HEYGEN_API_KEY", "label": "HeyGen", "need": "озвучка клоном голоса и аватар",
     "link": "https://platform.heygen.com/api-keys", "optional": False},
    {"name": "YOUTUBE_API_KEY", "label": "YouTube Data API", "need": "поиск конкурентов на YouTube, бесплатно",
     "link": "https://console.cloud.google.com/apis/credentials", "optional": True},
    {"name": "SCRAPECREATORS_API_KEY", "label": "ScrapeCreators",
     "need": "поиск конкурентов в Instagram, TikTok, YouTube, Threads (кредиты)",
     "link": "https://app.scrapecreators.com", "optional": True},
    {"name": "PIXABAY_API_KEY", "label": "Pixabay", "need": "стоковые видео и фото для перебивок",
     "link": "https://pixabay.com/api/docs/", "optional": True},
    {"name": "PEXELS_API_KEY", "label": "Pexels", "need": "стоковые видео (выдача новых ключей приостановлена)",
     "link": "https://www.pexels.com/api/", "optional": True},
]
NAMES = {k["name"] for k in KEYS}


def keys_path() -> Path:
    if os.environ.get("KP_KEYS_FILE"):
        return Path(os.environ["KP_KEYS_FILE"])
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "kp-video" / "keys.env"


def read_file() -> dict:
    p, out = keys_path(), {}
    if p.is_file():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k and v:
                out[k] = v
    return out


def load_user_keys() -> None:
    """Fill os.environ from the keys file without overriding variables that are already set."""
    for k, v in read_file().items():
        if k not in os.environ:
            os.environ[k] = v


def save_key(name: str, value: str) -> None:
    if name not in NAMES:
        raise ValueError("unknown key " + name)
    value = value.strip().strip('"').strip("'")
    if not value or any(c in value for c in "\r\n= ") or len(value) > 500:
        raise ValueError("ключ пустой или содержит пробел, перевод строки или «=»")
    data = read_file()
    data[name] = value
    p = keys_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    text = "# kp-video: ключи сервисов. Не пересылать и не коммитить.\n" + \
           "".join(f"{k}={v}\n" for k, v in data.items())
    tmp = p.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    if os.name != "nt":
        os.chmod(tmp, 0o600)
    os.replace(tmp, p)


def delete_key(name: str) -> None:
    data = read_file()
    if data.pop(name, None) is not None:
        p = keys_path()
        p.write_text("# kp-video: ключи сервисов. Не пересылать и не коммитить.\n" +
                     "".join(f"{k}={v}\n" for k, v in data.items()), encoding="utf-8")


def current(name: str) -> tuple[str | None, str]:
    """Value and where it comes from: env (variable or .env loaded by a script) or file."""
    f = read_file()
    if os.environ.get(name) and os.environ.get(name) != f.get(name):
        return os.environ[name], "env"
    if f.get(name):
        return f[name], "file"
    return None, ""


def _get(url: str, headers: dict, timeout: int = 30) -> tuple[int, str]:
    req = urllib.request.Request(url, headers=dict(headers, **{"User-Agent": UA}))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            body = e.read(4000).decode("utf-8", "replace")
        except Exception:
            body = ""
        return e.code, body
    except urllib.error.URLError as e:
        return 0, str(e.reason)


def check_key(name: str, value: str | None = None) -> dict:
    """Free check request. Returns {"ok": bool, "message": str}; the key itself is never in the message."""
    value = value or current(name)[0]
    if not value:
        return {"ok": False, "message": "не задан"}
    if name == "HEYGEN_API_KEY":
        code, body = _get("https://api.heygen.com/v3/models/audio/voices?type=private&limit=1", {"x-api-key": value})
        if code == 200:
            return {"ok": True, "message": "ключ работает. Кредиты API HeyGen покупаются отдельно от подписки"}
    elif name == "SCRAPECREATORS_API_KEY":
        code, body = _get("https://api.scrapecreators.com/v1/account/credit-balance", {"x-api-key": value})
        if code == 200:
            try:
                n = json.loads(body).get("creditCount")
            except ValueError:
                n = None
            return {"ok": True, "message": f"ключ работает, кредитов: {n}" if n is not None else "ключ работает"}
    elif name == "YOUTUBE_API_KEY":
        code, body = _get("https://www.googleapis.com/youtube/v3/videos?part=id&id=jNQXAC9IVRw",
                          {"x-goog-api-key": value})
        if code == 200:
            return {"ok": True, "message": "ключ работает (проверка — 1 единица бесплатной квоты)"}
        if code == 403 and ("ACCESS_DENIED" in body or "API_KEY_SERVICE_BLOCKED" in body or "blocked" in body):
            return {"ok": False, "message": "Google отказал (403): в ограничениях ключа выбран не тот API — "
                                            "откройте ключ и отметьте YouTube Data API v3"}
        if code == 403 and "SERVICE_DISABLED" in body:
            return {"ok": False, "message": "Google отказал (403): YouTube Data API не включён в проекте — "
                                            "включите его в Library"}
    elif name == "PIXABAY_API_KEY":
        q = urllib.parse.urlencode({"key": value, "q": "city", "per_page": 3})
        code, body = _get("https://pixabay.com/api/?" + q, {})
        if code == 200:
            return {"ok": True, "message": "ключ работает"}
    elif name == "PEXELS_API_KEY":
        code, body = _get("https://api.pexels.com/v1/search?query=city&per_page=1", {"Authorization": value})
        if code == 200:
            return {"ok": True, "message": "ключ работает"}
    else:
        return {"ok": False, "message": "неизвестный ключ"}
    if code == 0:
        return {"ok": False, "message": "нет связи с сервисом: " + body[:150]}
    if code in (401, 403) or (code == 400 and "key" in body.lower()):
        return {"ok": False, "message": f"сервис не принял ключ (HTTP {code}) — проверьте, что скопирован целиком"}
    if code == 402:
        return {"ok": False, "message": "ключ принят, но нет кредитов (HTTP 402)"}
    if code == 429:
        return {"ok": False, "message": "сервис ограничил частоту запросов (HTTP 429) — проверьте позже"}
    return {"ok": False, "message": f"ответ сервиса HTTP {code}"}


def status(check: bool = False) -> list[dict]:
    rows = []
    for k in KEYS:
        value, src = current(k["name"])
        row = dict(k, set=bool(value), source=src)
        if check and value:
            row.update(check_key(k["name"], value))
        rows.append(row)
    return rows


def main() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    p = sub.add_parser("check")
    p.add_argument("names", nargs="*")
    sub.add_parser("path")
    a = ap.parse_args()
    if a.cmd == "path":
        print(keys_path())
        return
    names = set(a.names) if a.cmd == "check" and a.names else None
    for r in status(check=a.cmd == "check"):
        if names and r["name"] not in names:
            continue
        line = f"{'есть' if r['set'] else 'нет '}  {r['name']:24} {r['label']}"
        if r["set"] and r["source"] == "env":
            line += " (из переменной окружения или .env)"
        if "message" in r:
            line += f" — {'OK' if r['ok'] else 'ОШИБКА'}: {r['message']}"
        print(line)


if __name__ == "__main__":
    main()
