"""Own recording for kp-video (mode "own"): the user films the whole video himself, no HeyGen voice or avatar.

Commands:
  probe       size, fps, duration, rotation, sound of a recording; warnings (horizontal, no sound, low fps)
  transcribe  words with timings from the recording: audio/words_raw.json (faster-whisper or GigaAM)
  suggest     what to cut: long pauses, filler candidates, repeated phrases (retakes) with word indices
  cut         cut the recording by words: drops pauses and chosen words, writes the files kp-video uses:
              avatar/own.mp4 (picture, muted in montage), audio/voice.wav, audio/words.json, audio/captions.json,
              avatar/segments.json (one segment over the whole video), audio/cut.json (what was kept)

Several takes: run cut with --video a.mp4 --video b.mp4 after transcribe on each; or glue them first with ffmpeg.

Examples:
  python own.py probe --video raw/take1.mp4
  python own.py transcribe --video raw/take1.mp4 --out videos/2026-12-02_slug [--engine gigaam] [--model large-v3]
  python own.py suggest --words videos/2026-12-02_slug/audio/words_raw.json
  python own.py cut --video raw/take1.mp4 --folder videos/2026-12-02_slug --max-pause 0.35 --drop 12,13,40-47 [--dry-run]

Words in words_raw.json may be corrected by hand (field "text"; do not change times) before cut.
Needs ffmpeg in PATH. transcribe needs faster-whisper (pip install faster-whisper) or GigaAM
(pip install git+https://github.com/salute-developers/GigaAM). Standard library otherwise.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

FILLERS = ["э", "ээ", "эээ", "эм", "мм", "ммм", "а-а", "ну", "вот", "типа", "короче", "как бы", "в общем", "значит"]


def die(msg: str) -> None:
    sys.exit("ошибка: " + msg)


def tool(name: str) -> str:
    p = shutil.which(name)
    if not p:
        die(f"{name} не найден в PATH (references/setup.md)")
    return p


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        die(f"{Path(cmd[0]).name}: {r.stderr.strip()[-800:]}")


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def probe_info(video: Path) -> dict:
    r = subprocess.run([tool("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format",
                        str(video)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        die(f"ffprobe не открыл {video}: {r.stderr.strip()[-300:]}")
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in d["streams"] if s.get("codec_type") == "audio"), None)
    info = {"file": str(video), "duration": round(float(d["format"].get("duration", 0)), 3), "audio": bool(a)}
    if v:
        w, h = int(v.get("width", 0)), int(v.get("height", 0))
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(sd["rotation"])
        rot = rot or int((v.get("tags") or {}).get("rotate", 0) or 0)
        if abs(rot) % 180 == 90:
            w, h = h, w
        num, den = (v.get("avg_frame_rate") or "0/1").split("/")
        fps = round(float(num) / float(den), 3) if float(den) else 0.0
        rnum, rden = (v.get("r_frame_rate") or "0/1").split("/")
        rfps = round(float(rnum) / float(rden), 3) if float(rden) else 0.0
        info.update({"width": w, "height": h, "fps": fps, "rotation": rot, "vfr": abs(fps - rfps) > 0.5,
                     "orientation": "vertical" if h > w else ("horizontal" if w > h else "square")})
    if a:
        info.update({"sample_rate": int(a.get("sample_rate", 0)), "channels": a.get("channels")})
    warn = []
    if not v:
        warn.append("нет видео")
    elif info["orientation"] != "vertical":
        warn.append(f"кадр {info['orientation']} {info['width']}x{info['height']}: для 9:16 нужен кроп, поля или другая раскладка")
    if v and info["height"] < 1280 and info["width"] < 1280:
        warn.append("разрешение ниже 720p: на 1080x1920 будет мыльно")
    if v and info["fps"] and info["fps"] < 24:
        warn.append(f"{info['fps']} кадр/с: движение будет дёрганым")
    if v and info.get("vfr"):
        warn.append("переменная частота кадров (телефон): при нарезке приводится к постоянной")
    if not a:
        warn.append("нет звука: голос взять неоткуда")
    info["warnings"] = warn
    return info


def cmd_probe(a) -> None:
    for v in a.video:
        print(json.dumps(probe_info(Path(v)), ensure_ascii=False, indent=1))


# ---------- recognition ----------

def to_wav(src: Path, dst: Path, sr: int, mono: bool = True) -> None:
    cmd = [tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vn"]
    if mono:
        cmd += ["-ac", "1"]
    run(cmd + ["-ar", str(sr), "-c:a", "pcm_s16le", str(dst)])


def media_duration(path: Path) -> float:
    return probe_info(path)["duration"]


def cut_points(path: Path, max_len: float = 22.0) -> list[tuple[float, float]]:
    """Chunks up to max_len s, borders in the middle of pauses (GigaAM takes <= 25 s per call)."""
    out = subprocess.run([tool("ffmpeg"), "-hide_banner", "-nostats", "-i", str(path), "-af",
                          "silencedetect=noise=-35dB:d=0.25", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    mids = [(s + e) / 2 for s, e in zip(starts, ends)]
    total = media_duration(path)
    chunks, cur = [], 0.0
    while total - cur > max_len:
        cand = [m for m in mids if cur + 3 < m <= cur + max_len]
        nxt = cand[-1] if cand else cur + max_len
        chunks.append((cur, nxt))
        cur = nxt
    chunks.append((cur, total))
    return chunks


def run_gigaam(wav: Path, model_name: str, device: str) -> list[dict]:
    try:
        import gigaam  # type: ignore
    except ImportError:
        die("GigaAM не установлен: pip install git+https://github.com/salute-developers/GigaAM")
    model = gigaam.load_model(model_name, device=device) if device else gigaam.load_model(model_name)
    words = []
    with tempfile.TemporaryDirectory() as td:
        for i, (s, e) in enumerate(cut_points(wav)):
            part = Path(td) / f"p{i}.wav"
            run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav),
                 "-ss", f"{s:.3f}", "-to", f"{e:.3f}", "-ac", "1", "-ar", "16000", str(part)])
            res = model.transcribe(str(part), word_timestamps=True)
            for w in getattr(res, "words", []) or []:
                words.append({"text": w.text, "start": round(s + w.start, 3), "end": round(s + w.end, 3)})
    return words


def run_faster_whisper(wav: Path, model_name: str, device: str) -> list[dict]:
    try:
        from faster_whisper import WhisperModel  # type: ignore
        import numpy as np  # type: ignore
    except ImportError:
        die("faster-whisper не установлен: pip install faster-whisper")
    import wave
    dev = device or "cpu"
    model = WhisperModel(model_name, device=dev, compute_type="int8" if dev == "cpu" else "float16")
    # Samples instead of a path: faster-whisper 1.2 decodes paths with PyAV and breaks on av>=16.
    with wave.open(str(wav), "rb") as f:
        audio = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    segs, _ = model.transcribe(audio, language="ru", word_timestamps=True)
    return [{"text": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
            for s in segs for w in s.words if w.word.strip()]


ENGINES = {"faster-whisper": (run_faster_whisper, "large-v3"), "gigaam": (run_gigaam, "v3_e2e_rnnt")}


def cmd_transcribe(a) -> None:
    video = Path(a.video)
    info = probe_info(video)
    if not info["audio"]:
        die(f"в {video} нет звука")
    out = Path(a.out) / "audio"
    out.mkdir(parents=True, exist_ok=True)
    fn, default_model = ENGINES[a.engine]
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "in16k.wav"
        to_wav(video, wav, 16000)
        words = fn(wav, a.model or default_model, a.device)
    if not words:
        die("распознавание не вернуло слов: проверьте звук записи")
    words = [{"i": i, **w} for i, w in enumerate(words)]
    name = "words_raw.json" if not a.take else f"words_raw_{a.take}.json"
    write_json(out / name, {"source": str(video), "engine": a.engine, "model": a.model or default_model,
                            "duration": info["duration"], "words": words})
    print(f"{len(words)} слов, {info['duration']:.1f} с записи -> {out / name}")
    print("Распознавание с ошибками: проверьте текст (поле text), времена не меняйте.")


# ---------- suggestions ----------

def _norm(t: str) -> str:
    return re.sub(r"[^\w-]+", "", t.lower().replace("ё", "е"))


def load_words(path: Path) -> list[dict]:
    d = json.loads(path.read_text(encoding="utf-8"))
    words = d["words"] if isinstance(d, dict) else d
    return [{"i": w.get("i", i), "text": w["text"], "start": float(w["start"]), "end": float(w["end"])}
            for i, w in enumerate(words)]


def cmd_suggest(a) -> None:
    words = load_words(Path(a.words))
    print(f"Слов: {len(words)}, речь {words[0]['start']:.2f}–{words[-1]['end']:.2f} с\n")
    print(f"Паузы длиннее {a.max_pause} с (cut укоротит их сам):")
    n = 0
    for p, w in zip(words, words[1:]):
        gap = w["start"] - p["end"]
        if gap > a.max_pause:
            n += 1
            print(f"  {p['end']:.2f}–{w['start']:.2f}  {gap:.2f} с  после слова {p['i']} «{p['text']}»")
    print(f"  всего {n}\n")
    print("Слова-паразиты — кандидаты (решите по смыслу: «ну», «вот» бывают нужными):")
    one = {f for f in FILLERS if " " not in f}
    two = {f for f in FILLERS if " " in f}
    for k, w in enumerate(words):
        t = _norm(w["text"])
        pair = t + " " + _norm(words[k + 1]["text"]) if k + 1 < len(words) else ""
        if t in one:
            print(f"  {w['i']}  {w['start']:.2f}  «{w['text']}»")
        elif pair in two:
            print(f"  {w['i']}-{words[k + 1]['i']}  {w['start']:.2f}  «{w['text']} {words[k + 1]['text']}»")
    print("\nПовторы фраз (возможный дубль — обычно оставляют последнюю попытку):")
    seen: dict[str, int] = {}
    n = a.ngram
    for k in range(len(words) - n + 1):
        key = " ".join(_norm(words[k + j]["text"]) for j in range(n))
        if key in seen and words[k]["start"] - words[seen[key]]["start"] < a.window:
            s = seen[key]
            print(f"  «{key}»: слова {words[s]['i']} ({words[s]['start']:.2f} с) и {words[k]['i']} ({words[k]['start']:.2f} с)"
                  f" — убрать дубль: --drop {words[s]['i']}-{words[k]['i'] - 1}")
        seen[key] = k
    print("\nДальше: python own.py cut ... --drop <индексы через запятую, диапазоны через дефис>")


# ---------- cut ----------

def parse_drop(spec: str | None) -> set[int]:
    out: set[int] = set()
    for part in (spec or "").replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            x, y = part.split("-", 1)
            out.update(range(int(x), int(y) + 1))
        else:
            out.add(int(part))
    return out


def keep_ranges(words: list[dict], drop: set[int], max_pause: float, pad: float, total: float) -> list[tuple[float, float]]:
    kept = [w for w in words if w["i"] not in drop]
    if not kept:
        die("после --drop не осталось слов")
    groups: list[list[dict]] = [[kept[0]]]
    for p, w in zip(kept, kept[1:]):
        dropped_between = any(p["i"] < d < w["i"] for d in drop)
        if w["start"] - p["end"] > max_pause or dropped_between:
            groups.append([w])
        else:
            groups[-1].append(w)
    ranges = []
    for g in groups:
        s = max(0.0, g[0]["start"] - pad)
        e = min(total, g[-1]["end"] + pad)
        if ranges and s <= ranges[-1][1]:
            ranges[-1] = (ranges[-1][0], max(ranges[-1][1], e))
        else:
            ranges.append((s, e))
    return [(round(s, 3), round(e, 3)) for s, e in ranges]


def captions(words: list[dict]) -> list[dict]:
    """Caption format of @remotion/captions."""
    return [{"text": (" " if i else "") + w["text"], "startMs": round(w["start"] * 1000),
             "endMs": round(w["end"] * 1000), "timestampMs": round((w["start"] + w["end"]) * 500),
             "confidence": None} for i, w in enumerate(words)]


def cmd_cut(a) -> None:
    folder = Path(a.folder)
    videos = [Path(v) for v in a.video]
    takes = []
    for n, v in enumerate(videos):
        wpath = Path(a.words[n]) if a.words else folder / "audio" / ("words_raw.json" if len(videos) == 1 else f"words_raw_{n + 1}.json")
        if not wpath.exists():
            die(f"нет {wpath}: сначала transcribe (для нескольких дублей — --take 1, 2 …) или укажите --words")
        info = probe_info(v)
        words = load_words(wpath)
        drop = parse_drop(a.drop if len(videos) == 1 else (a.drop_take[n] if a.drop_take and n < len(a.drop_take) else ""))
        takes.append((v, info, words, keep_ranges(words, drop, a.max_pause, a.pad, info["duration"]), drop))
    fps = a.fps
    plan, new_words, t_out = [], [], 0.0
    for n, (v, info, words, ranges, drop) in enumerate(takes):
        for s, e in ranges:
            plan.append({"take": n, "file": str(v), "start": s, "end": e, "out_start": round(t_out, 3)})
            for w in words:
                if w["i"] in drop or w["start"] < s - 1e-3 or w["end"] > e + 1e-3:
                    continue
                new_words.append({"text": w["text"], "start": round(w["start"] - s + t_out, 3),
                                  "end": round(w["end"] - s + t_out, 3), "src": [n, w["i"]]})
            t_out += e - s
    before = sum(t[1]["duration"] for t in takes)
    print(f"Было {before:.1f} с, станет {t_out:.1f} с, кусков {len(plan)}, слов {len(new_words)}")
    if a.dry_run:
        for p in plan:
            print(f"  дубль {p['take'] + 1}: {p['start']:.2f}–{p['end']:.2f} -> {p['out_start']:.2f}")
        return
    out_v = folder / "avatar" / "own.mp4"
    out_a = folder / "audio" / "voice.wav"
    out_v.parent.mkdir(parents=True, exist_ok=True)
    out_a.parent.mkdir(parents=True, exist_ok=True)
    W, H = (a.size.split("x") if a.size else (None, None))
    inputs, chains, cat = [], [], []
    for n, (v, *_rest) in enumerate(takes):
        inputs += ["-i", str(v)]
    fade = 0.012
    for k, p in enumerate(plan):
        n, s, e = p["take"], p["start"], p["end"]
        vf = f"[{n}:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,fps={fps}"
        if W:
            vf += f",scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        chains.append(vf + f"[v{k}]")
        d = e - s
        chains.append(f"[{n}:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,aresample=48000,"
                      f"afade=t=in:d={fade},afade=t=out:st={max(0, d - fade):.3f}:d={fade}[a{k}]")
        cat.append(f"[v{k}][a{k}]")
    graph = ";".join(chains) + ";" + "".join(cat) + f"concat=n={len(plan)}:v=1:a=1[v][a]"
    with tempfile.TemporaryDirectory() as td:
        gfile = Path(td) / "graph.txt"
        gfile.write_text(graph, encoding="utf-8")
        tmp = Path(td) / "cut.mp4"
        run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *inputs, "-filter_complex_script", str(gfile),
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf),
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(tmp)])
        run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(tmp), "-map", "0:v", "-c:v", "copy",
             "-an", str(out_v)])
        af = ["-af", "afftdn=nr=10:nf=-40"] if a.denoise else []
        run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(tmp), "-vn", *af, "-ac", "1",
             "-ar", "48000", "-c:a", "pcm_s16le", str(out_a)])
    dur = media_duration(out_a)
    words_out = [{"i": i, **w} for i, w in enumerate(new_words)]
    write_json(folder / "audio" / "words.json", {"source": "voice.wav", "mode": "own", "duration": round(dur, 3),
                                                 "words": words_out})
    write_json(folder / "audio" / "captions.json", captions(words_out))
    vi = probe_info(out_v)
    write_json(folder / "avatar" / "segments.json", [{"id": "own", "start": 0.0, "end": round(dur, 3),
                                                      "duration": round(dur, 3), "clip": "avatar/own.mp4",
                                                      "clip_duration": vi["duration"], "text": "своя запись"}])
    write_json(folder / "audio" / "cut.json", {"max_pause": a.max_pause, "pad": a.pad, "fps": fps,
                                               "takes": [str(t[0]) for t in takes],
                                               "drop": [sorted(t[4]) for t in takes], "pieces": plan})
    print(f"Готово: {out_v} ({vi['width']}x{vi['height']}), {out_a} ({dur:.2f} с), words.json, captions.json, segments.json")
    print("Послушайте voice.wav на стыках. Громкость выравнивает npm run loudnorm на монтаже.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe", help="параметры записи и предупреждения")
    p.add_argument("--video", action="append", required=True)
    p.set_defaults(fn=cmd_probe)
    p = sub.add_parser("transcribe", help="слова с таймкодами -> audio/words_raw.json")
    p.add_argument("--video", required=True)
    p.add_argument("--out", required=True, help="папка ролика")
    p.add_argument("--engine", choices=ENGINES, default="faster-whisper")
    p.add_argument("--model", help="по умолчанию: " + ", ".join(f"{k}={v[1]}" for k, v in ENGINES.items()))
    p.add_argument("--device", default="", help="cpu или cuda")
    p.add_argument("--take", type=int, help="номер дубля: words_raw_<N>.json")
    p.set_defaults(fn=cmd_transcribe)
    p = sub.add_parser("suggest", help="паузы, паразиты, повторы — что вырезать")
    p.add_argument("--words", required=True)
    p.add_argument("--max-pause", type=float, default=0.35)
    p.add_argument("--window", type=float, default=10.0, help="повтор ищется в пределах стольких секунд")
    p.add_argument("--ngram", type=int, default=2, help="сколько слов подряд должно совпасть")
    p.set_defaults(fn=cmd_suggest)
    p = sub.add_parser("cut", help="нарезка записи по словам -> файлы ролика")
    p.add_argument("--video", action="append", required=True, help="запись; несколько — дубли подряд")
    p.add_argument("--folder", required=True, help="папка ролика")
    p.add_argument("--words", action="append", help="words_raw для каждой записи (по умолчанию из audio/)")
    p.add_argument("--drop", help="индексы слов для удаления: 5,12-14 (одна запись)")
    p.add_argument("--drop-take", action="append", help="то же для каждого дубля по порядку")
    p.add_argument("--max-pause", type=float, default=0.35, help="паузы длиннее укорачиваются до 2×pad")
    p.add_argument("--pad", type=float, default=0.08, help="запас до и после слова, с")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--size", help="привести к размеру, напр. 1080x1920 (для дублей разного размера)")
    p.add_argument("--crf", type=int, default=18)
    p.add_argument("--denoise", action="store_true", help="лёгкое шумоподавление ffmpeg afftdn")
    p.add_argument("--dry-run", action="store_true", help="показать куски, ничего не писать")
    p.set_defaults(fn=cmd_cut)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
