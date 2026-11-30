"""HeyGen v3 for kp-video: environment check, voices, looks, TTS with word timings, audio segments, avatar clips.

Standard library only. API key: environment variable HEYGEN_API_KEY.
Paid commands (tts, avatar) only print what would be sent unless --yes is given.

Examples:
  python heygen.py check
  python heygen.py voices
  python heygen.py looks --ownership private
  python heygen.py tts --script script/script_v1.json --voice <voice_id> --out audio [--pron ../../pronunciation.json] [--yes]
  python heygen.py segments --words audio/words.json --audio audio/voice.wav --ranges 0-3.4,21-24.5,40-end --out avatar
  python heygen.py avatar --segments avatar/segments.json --look <look_id> [--webm] [--only v1,v3] [--yes]

API facts and sources: ../references/heygen.md
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

API = "https://api.heygen.com"
MARKUP = re.compile(r"\{([^{}|]+)\|([^{}]+)\}")
CHARS_PER_SEC_RU = 15.0  # rough speech rate for estimates only


# ---------- helpers ----------

def die(msg: str) -> None:
    print(f"ОШИБКА: {msg}", file=sys.stderr)
    sys.exit(1)


def key() -> str:
    k = os.environ.get("HEYGEN_API_KEY", "").strip()
    if not k:
        die("не задан HEYGEN_API_KEY (ключ из настроек HeyGen → API)")
    return k


def request(method: str, path: str, body: dict | None = None, raw: bytes | None = None,
            content_type: str = "application/json", query: str = "") -> dict:
    url = API + path + (("?" + query) if query else "")
    data = raw if raw is not None else (json.dumps(body).encode("utf-8") if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("x-api-key", key())
    req.add_header("Accept", "application/json")
    if data is not None:
        req.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            err = json.loads(txt).get("error", {})
            die(f"HeyGen {e.code} {err.get('code')}: {err.get('message')} (param={err.get('param')}, request_id={err.get('request_id')})")
        except json.JSONDecodeError:
            die(f"HeyGen {e.code}: {txt[:500]}")
    except urllib.error.URLError as e:
        die(f"нет связи с {API}: {e.reason}")
    return {}


def download(url: str, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=600) as r, open(dst, "wb") as f:
        shutil.copyfileobj(r, f)


def tool(name: str) -> str:
    p = shutil.which(name)
    if not p:
        die(f"{name} не найден в PATH")
    return p


def media_duration(path: Path) -> float:
    out = subprocess.run([tool("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------- script markup ----------

def load_script_text(script_path: Path) -> str:
    """Display text with markup: chosen hook + blocks, one per line."""
    if not script_path.exists():
        die(f"нет файла сценария {script_path}")
    s = json.loads(script_path.read_text(encoding="utf-8"))
    parts = []
    hooks = s.get("hooks") or []
    chosen = [h for h in hooks if h.get("chosen")]
    if hooks and not chosen:
        die("в сценарии не выбран хук (hooks[].chosen)")
    parts += [h["text"] for h in chosen]
    parts += [b["text"] for b in s.get("blocks", [])]
    return "\n".join(p.strip() for p in parts if p.strip())


def apply_pron(text: str, pron: dict[str, str]) -> str:
    """Wrap dictionary words that are not already marked up: HeyGen -> {HeyGen|Хэйджен}."""
    if not pron:
        return text
    pieces, last = [], 0
    for m in MARKUP.finditer(text):
        pieces.append(("plain", text[last:m.start()]))
        pieces.append(("mark", m.group(0)))
        last = m.end()
    pieces.append(("plain", text[last:]))
    out = []
    for kind, chunk in pieces:
        if kind == "plain":
            for word, say in sorted(pron.items(), key=lambda kv: -len(kv[0])):
                chunk = re.sub(rf"(?<![\w{{|]){re.escape(word)}(?![\w}}|])", f"{{{word}|{say}}}", chunk)
        out.append(chunk)
    return "".join(out)


def build_texts(marked: str) -> tuple[str, str, list[int]]:
    """Returns display text, TTS text and for each TTS char the index of its display char."""
    disp, tts, mp = [], [], []
    last = 0
    for m in MARKUP.finditer(marked):
        for ch in marked[last:m.start()]:
            mp.append(len(disp)); disp.append(ch); tts.append(ch)
        d, t = m.group(1), m.group(2)
        ds = len(disp)
        disp.extend(d)
        for k, ch in enumerate(t):
            mp.append(ds + min(len(d) - 1, k * len(d) // max(1, len(t))))
            tts.append(ch)
        last = m.end()
    for ch in marked[last:]:
        mp.append(len(disp)); disp.append(ch); tts.append(ch)
    return "".join(disp), "".join(tts), mp


def words_from_chars(display: str, tts: str, mp: list[int], chars: list[dict]) -> list[dict]:
    """Display words with timings taken from HeyGen character timestamps."""
    got = "".join(c.get("text", "") or "" for c in chars)
    # Align returned characters to the TTS text (they should match 1:1; difflib covers normalization drift).
    tts_time: dict[int, tuple[float, float]] = {}
    if len(got) == len(tts) and len(chars) == len(tts):
        for i, c in enumerate(chars):
            tts_time[i] = (float(c["start_time"]), float(c["end_time"]))
    else:
        flat = []  # (char, start, end) per returned character symbol
        for c in chars:
            for ch in (c.get("text") or ""):
                flat.append((ch, float(c["start_time"]), float(c["end_time"])))
        sm = difflib.SequenceMatcher(a=tts, b="".join(x[0] for x in flat), autojunk=False)
        for tag, a0, a1, b0, b1 in sm.get_opcodes():
            if tag == "equal":
                for k in range(a1 - a0):
                    tts_time[a0 + k] = flat[b0 + k][1:]
    disp_time: dict[int, list[float]] = {}
    for ti, (st, en) in tts_time.items():
        di = mp[ti]
        cur = disp_time.setdefault(di, [st, en])
        cur[0], cur[1] = min(cur[0], st), max(cur[1], en)
    words = []
    for m in re.finditer(r"\S+", display):
        if not re.search(r"\w", m.group(0)):
            continue  # dashes and other punctuation-only tokens
        ts = [disp_time[i] for i in range(m.start(), m.end()) if i in disp_time]
        words.append({"i": len(words), "text": m.group(0),
                      "start": round(min(t[0] for t in ts), 3) if ts else None,
                      "end": round(max(t[1] for t in ts), 3) if ts else None})
    # Fill gaps by interpolation between neighbours.
    for k, w in enumerate(words):
        if w["start"] is None:
            prev_end = next((words[j]["end"] for j in range(k - 1, -1, -1) if words[j]["end"] is not None), 0.0)
            nxt = next((words[j]["start"] for j in range(k + 1, len(words)) if words[j]["start"] is not None), prev_end)
            w["start"], w["end"], w["interpolated"] = prev_end, nxt, True
    return words


def words_from_api_words(display: str, api_words: list[dict]) -> list[dict]:
    disp_words = [m.group(0) for m in re.finditer(r"\S+", display) if re.search(r"\w", m.group(0))]
    if len(disp_words) != len(api_words):
        die(f"слов в тексте {len(disp_words)}, в ответе HeyGen {len(api_words)}: нужны таймкоды символов")
    return [{"i": i, "text": d, "start": round(float(w["start_time"]), 3), "end": round(float(w["end_time"]), 3)}
            for i, (d, w) in enumerate(zip(disp_words, api_words))]


def captions(words: list[dict]) -> list[dict]:
    """Caption format of @remotion/captions."""
    return [{"text": (" " if i else "") + w["text"], "startMs": round(w["start"] * 1000),
             "endMs": round(w["end"] * 1000), "timestampMs": round((w["start"] + w["end"]) * 500),
             "confidence": None} for i, w in enumerate(words)]


# ---------- commands ----------

def cmd_check(a) -> None:
    ok = True
    for name in ("ffmpeg", "ffprobe", "node", "npx"):
        p = shutil.which(name)
        print(f"  {'OK ' if p else 'НЕТ'} {name}" + (f"  {p}" if p else ""))
        ok &= bool(p)
    if not os.environ.get("HEYGEN_API_KEY"):
        print("  НЕТ HEYGEN_API_KEY"); ok = False
    else:
        r = request("GET", "/v3/models/audio/voices", query="type=private&limit=1")
        print(f"  OK  HeyGen API, своих голосов на первой странице: {len(r.get('data', []))}")
    print("Готово." if ok else "Не хватает компонентов — см. выше.")


def cmd_voices(a) -> None:
    token, rows = "", []
    while True:
        q = f"type={a.type}&limit=100" + (f"&token={token}" if token else "")
        r = request("GET", "/v3/models/audio/voices", query=q)
        rows += r.get("data", [])
        token = r.get("next_token")
        if not r.get("has_more") or not token:
            break
    for v in rows:
        print(f"{v.get('voice_id')}  {v.get('status', ''):7} {v.get('mode', ''):12} {v.get('language', '')}  {v.get('name')}")


def cmd_looks(a) -> None:
    token, rows = "", []
    while True:
        q = f"limit=50&ownership={a.ownership}" + (f"&token={token}" if token else "")
        r = request("GET", "/v3/avatars/looks", query=q)
        rows += r.get("data", [])
        token = r.get("next_token")
        if not r.get("has_more") or not token:
            break
    for l in rows:
        print(f"{l.get('id')}  {l.get('avatar_type', ''):13} {l.get('preferred_orientation', '') or '':9} "
              f"engines={','.join(l.get('supported_api_engines') or [])}  {l.get('name')}")


def cmd_tts(a) -> None:
    pron = json.loads(Path(a.pron).read_text(encoding="utf-8")) if a.pron else {}
    marked = apply_pron(load_script_text(Path(a.script)), pron)
    display, tts, mp = build_texts(marked)
    if len(tts) > 10000:
        die(f"текст {len(tts)} символов, HeyGen TTS принимает до 10 000")
    body = {"voice_id": a.voice, "text": tts, "model": a.model, "language": a.language, "with_timestamps": True}
    if a.speed:
        body["speed"] = a.speed
    out = Path(a.out)
    write_json(out / "tts_request.json", body)
    est = len(tts) / CHARS_PER_SEC_RU
    print(f"TTS: {len(tts)} символов, ~{est:.0f} с речи, голос {a.voice}, модель {a.model}.")
    print("Текст для голоса:\n" + tts)
    if not a.yes:
        print("\nНичего не отправлено. Цена — по тарифу HeyGen (см. references/heygen.md). Для запуска добавьте --yes после «да» пользователя.")
        return
    r = request("POST", "/v3/models/audio/tts", body=body).get("data", {})
    write_json(out / "tts_response.json", r)
    if not r.get("audio_url"):
        die("в ответе нет audio_url — см. tts_response.json")
    raw = out / "voice_download"
    download(r["audio_url"], raw)
    wav = out / "voice.wav"
    subprocess.run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(raw), "-c:a", "pcm_s16le", str(wav)], check=True)
    raw.unlink(missing_ok=True)
    if r.get("original_characters"):
        words = words_from_chars(display, tts, mp, r["original_characters"])
    elif r.get("original_words"):
        words = words_from_api_words(display, r["original_words"])
    else:
        die("в ответе нет таймкодов (original_characters / original_words)")
    write_json(out / "words.json", {"source": "voice.wav", "tts": a.model, "voice_id": a.voice,
                                    "duration": r.get("duration"), "words": words})
    write_json(out / "captions.json", captions(words))
    interp = sum(1 for w in words if w.get("interpolated"))
    print(f"Готово: {wav} ({r.get('duration')} с), слов {len(words)}" + (f", без точных таймкодов {interp}" if interp else ""))


def snap(t: float, words: list[dict], min_gap: float) -> float:
    """Nearest pause midpoint to t (pause >= min_gap); returns t if none within 1.5 s."""
    best, dist = t, 1.5
    for w0, w1 in zip(words, words[1:]):
        gap = w1["start"] - w0["end"]
        if gap >= min_gap:
            mid = (w0["end"] + w1["start"]) / 2
            if abs(mid - t) < dist:
                best, dist = mid, abs(mid - t)
    return round(best, 3)


def cmd_segments(a) -> None:
    words = json.loads(Path(a.words).read_text(encoding="utf-8"))["words"]
    total = media_duration(Path(a.audio))
    out = Path(a.out)
    segs = []
    for n, rng in enumerate(a.ranges.split(","), 1):
        s, e = rng.split("-")
        st = 0.0 if float(s) <= 0 else snap(float(s), words, a.min_gap)
        en = total if e == "end" else snap(float(e), words, a.min_gap)
        wav = out / f"v{n}.wav"
        out.mkdir(parents=True, exist_ok=True)
        # Sample-accurate cut, no tempo change.
        subprocess.run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(a.audio), "-af",
                        f"atrim=start={st}:end={en},asetpts=PTS-STARTPTS", "-c:a", "pcm_s16le", str(wav)], check=True)
        text = " ".join(w["text"] for w in words if w["start"] >= st - 0.01 and w["end"] <= en + 0.01)
        segs.append({"id": f"v{n}", "start": st, "end": en, "duration": round(en - st, 3),
                     "audio": str(wav.as_posix()), "text": text, "clip": None, "service": "heygen", "job": None})
        print(f"v{n}: {st:.3f}–{en:.3f} ({en - st:.2f} с)  {text}")
    write_json(out / "segments.json", segs)
    print(f"Итого аватар: {sum(x['duration'] for x in segs):.1f} с из {total:.1f} с ({100 * sum(x['duration'] for x in segs) / total:.0f}%).")


def multipart(path: Path) -> tuple[bytes, str]:
    b = uuid.uuid4().hex
    mime = "audio/wav" if path.suffix.lower() == ".wav" else "audio/mpeg"
    head = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.name}\"\r\n"
            f"Content-Type: {mime}\r\n\r\n").encode()
    return head + path.read_bytes() + f"\r\n--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


def cmd_avatar(a) -> None:
    seg_path = Path(a.segments)
    segs = json.loads(seg_path.read_text(encoding="utf-8"))
    only = set(a.only.split(",")) if a.only else None
    todo = [s for s in segs if (only is None or s["id"] in only)]
    secs = sum(s["duration"] for s in todo)
    print(f"Аватар {a.look}: {len(todo)} клипов, {secs:.1f} с, {a.resolution}, 9:16, {'webm (прозрачный фон)' if a.webm else 'mp4'}.")
    if not a.yes:
        print("Ничего не отправлено. Цена — по тарифу HeyGen (см. references/heygen.md). Для запуска добавьте --yes после «да» пользователя.")
        return
    base = seg_path.parent
    for s in todo:
        wav = Path(s["audio"])
        if not wav.exists():
            wav = base / Path(s["audio"]).name
        data, ctype = multipart(wav)
        asset = request("POST", "/v3/assets", raw=data, content_type=ctype).get("data", {})
        body = {"type": "avatar", "avatar_id": a.look, "audio_asset_id": asset.get("asset_id"),
                "aspect_ratio": "9:16", "resolution": a.resolution, "title": f"kp-video {s['id']}"}
        if a.webm:
            body["output_format"] = "webm"
        if a.engine:
            body["engine"] = {"type": a.engine}
        vid = request("POST", "/v3/videos", body=body).get("data", {}).get("video_id")
        if not vid:
            die(f"{s['id']}: нет video_id в ответе")
        s["job"] = vid
        write_json(seg_path, segs)
        print(f"{s['id']}: задача {vid}, жду…", flush=True)
        t0 = time.time()
        while True:
            time.sleep(10)
            d = request("GET", f"/v3/videos/{vid}").get("data", {})
            st = d.get("status")
            if st == "completed":
                ext = "webm" if a.webm else "mp4"
                clip = base / f"{s['id']}.{ext}"
                download(d["video_url"], clip)
                s["clip"] = clip.as_posix()
                s["clip_duration"] = round(media_duration(clip), 3)
                write_json(seg_path, segs)
                diff = s["clip_duration"] - s["duration"]
                print(f"{s['id']}: готово {clip.name}, {s['clip_duration']} с (разница с отрезком {diff:+.3f} с)")
                break
            if st == "failed":
                die(f"{s['id']}: {d.get('failure_code')}: {d.get('failure_message')}")
            if time.time() - t0 > a.timeout:
                die(f"{s['id']}: не готово за {a.timeout} с, задача {vid} — проверить позже: GET /v3/videos/{vid}")


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    p = sub.add_parser("voices"); p.add_argument("--type", default="private", choices=["private", "public"]); p.set_defaults(fn=cmd_voices)
    p = sub.add_parser("looks"); p.add_argument("--ownership", default="private", choices=["private", "public"]); p.set_defaults(fn=cmd_looks)
    p = sub.add_parser("tts")
    p.add_argument("--script", required=True); p.add_argument("--voice", required=True); p.add_argument("--out", required=True)
    p.add_argument("--pron"); p.add_argument("--language", default="ru"); p.add_argument("--model", default="heygen-voice-1")
    p.add_argument("--speed", type=float, help="0.75–1.25"); p.add_argument("--yes", action="store_true"); p.set_defaults(fn=cmd_tts)
    p = sub.add_parser("segments")
    p.add_argument("--words", required=True); p.add_argument("--audio", required=True); p.add_argument("--out", required=True)
    p.add_argument("--ranges", required=True, help="начало-конец в секундах через запятую, 'end' — до конца")
    p.add_argument("--min-gap", type=float, default=0.2); p.set_defaults(fn=cmd_segments)
    p = sub.add_parser("avatar")
    p.add_argument("--segments", required=True); p.add_argument("--look", required=True)
    p.add_argument("--webm", action="store_true"); p.add_argument("--resolution", default="1080p")
    p.add_argument("--engine", help="avatar_iv, avatar_v, avatar_iii, heygen-avatar-6 …; по умолчанию решает HeyGen")
    p.add_argument("--only"); p.add_argument("--timeout", type=int, default=1800); p.add_argument("--yes", action="store_true")
    p.set_defaults(fn=cmd_avatar)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
