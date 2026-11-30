"""Сводит выводы прогонов runs/*.json в таблицы.

Запуск: python merge.py   (из любой папки; пути — относительно файла)
Пишет:
  table.csv     — все найденные аккаунты, строка = аккаунт × прогон (UTF-8 с BOM, открывается в Excel);
  accounts.csv  — уникальные аккаунты, кто их нашёл (вход для «снежного кома»);
  summary.md    — сравнение прогонов по площадкам.
"""
import csv, json, pathlib, re
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent
PLATFORMS = ["youtube", "instagram", "tiktok"]

def norm(url: str, handle: str, platform: str) -> str:
    u = (url or "").lower().split("?")[0].rstrip("/")
    u = re.sub(r"^https?://(www\.|m\.)?", "", u)
    if not u and handle:
        u = f"{platform}:{handle.lower().lstrip('@')}"
    return u

runs = []
for f in sorted((HERE / "runs").glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    d["run"] = f"{d.get('method')}-{d.get('model')}"
    runs.append(d)

rows, uniq = [], {}
for d in runs:
    for a in d.get("accounts", []):
        key = norm(a.get("url"), a.get("handle"), a.get("platform"))
        rows.append({"run": d["run"], "method": d.get("method"), "model": d.get("model"), **{k: a.get(k) for k in
                     ("platform", "name", "handle", "url", "followers", "hit_evidence", "lang", "why", "found_via", "source_url")}})
        u = uniq.setdefault(key, {"platform": a.get("platform"), "name": a.get("name"), "handle": a.get("handle"),
                                   "url": a.get("url"), "followers": a.get("followers"), "hit_evidence": a.get("hit_evidence"),
                                   "lang": a.get("lang"), "found_by": []})
        u["found_by"].append(d["run"])
        for k in ("followers", "hit_evidence"):
            if not u[k] and a.get(k):
                u[k] = a.get(k)

def write_csv(name, data, fields):
    with open(HERE / name, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in data:
            w.writerow({k: ("; ".join(v) if isinstance(v, list) else v) for k, v in r.items()})

write_csv("table.csv", rows, list(rows[0].keys()) if rows else ["run"])
ul = sorted(uniq.values(), key=lambda r: (PLATFORMS.index(r["platform"]) if r["platform"] in PLATFORMS else 9, -len(r["found_by"])))
write_csv("accounts.csv", ul, ["platform", "name", "handle", "url", "followers", "hit_evidence", "lang", "found_by"])

# summary.md
L = ["# Шаг 1, поиск конкурентов: сравнение прогонов", "",
     "Ниша: «конвейер контента». Площадки: YouTube, Instagram, TikTok. Дата: 28.11.2026.",
     "Строки — прогон (способ × модель). Ячейка: найдено / с подписчиками / с цифрами залёта / на русском.", "",
     "| Прогон | " + " | ".join(PLATFORMS) + " | Всего | Только у этого прогона | Вызовов | Запросов |",
     "|---|" + "---|" * (len(PLATFORMS) + 4)]
for d in runs:
    acc = d.get("accounts", [])
    cells = []
    for p in PLATFORMS:
        a = [x for x in acc if x.get("platform") == p]
        cells.append(f"{len(a)} / {sum(1 for x in a if x.get('followers'))} / {sum(1 for x in a if x.get('hit_evidence'))} / {sum(1 for x in a if x.get('lang') == 'ru')}")
    only = sum(1 for u in uniq.values() if u["found_by"] == [d["run"]])
    L.append(f"| {d['run']} | " + " | ".join(cells) + f" | {len(acc)} | {only} | {d.get('tool_calls', '')} | {len(d.get('queries', []))} |")
L += ["", f"Уникальных аккаунтов во всех прогонах: {len(uniq)}; найдены двумя и более прогонами: "
      f"{sum(1 for u in uniq.values() if len(set(u['found_by'])) > 1)}.", "", "## Проблемы по прогонам", ""]
for d in runs:
    L.append(f"**{d['run']}**")
    L += [f"- {p}" for p in d.get("problems", [])] or ["- —"]
    L.append("")
L += ["Файлы: `table.csv` — все строки, `accounts.csv` — уникальные аккаунты (вход для «снежного кома»), `runs/*.json` — сырые выводы."]
(HERE / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"прогонов {len(runs)}, строк {len(rows)}, уникальных {len(uniq)}")
