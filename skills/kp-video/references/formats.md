# Файлы проекта и ролика

Имена папок и файлов — латиницей без пробелов (их читают ffmpeg, Remotion и скрипты). Тексты — UTF-8. Время — секунды с тремя знаками от начала `voice.wav`. Версии не перезаписываются: `_v1`, `_v2`.

## Папка проекта
```
<project>/
  brief.md               ниша, аудитория, цель роликов, площадки, ограничения, id голоса и аватара HeyGen
  brand.json             визуальная система
  pronunciation.json     словарь произношения брендов: {"HeyGen": "Хэйджен"}
  research.md            разбор конкурентов и референсов
  ideas.json             банк идей с отзывами пользователя
  remotion/              один проект Remotion на все ролики
  videos/<YYYY-MM-DD>_<slug>/
```

## Папка ролика
```
videos/<date>_<slug>/
  progress.json          этап, контрольные точки A–E, утверждённые версии
  cost.json              оценка и факт затрат
  script/                script_vN.md, script_vN.json
  audio/                 voice.wav, tts_request.json, tts_response.json, words.json, captions.json
  avatar/                segments.json, v1.wav, v1.mp4|webm …
  storyboard/            storyboard.md, storyboard.json
  assets/                материалы и assets.json
  out/                   test_vN.mp4, final_vN.mp4
  qa/                    report.json, report.md, contact_sheet.png, safe_zone.png
```

## progress.json
```json
{
  "video_id": "2026-12-01_skolko-stoit-rolik",
  "stage": "voice",
  "checkpoints": {
    "A": {"status": "approved", "at": "2026-12-01", "what": "идея #8, brand.json v1"},
    "B": {"status": "approved", "at": "2026-12-01", "file": "script/script_v2.json"},
    "C": {"status": "pending"},
    "D": {"status": "pending"},
    "E": {"status": "pending"}
  },
  "log": [{"at": "2026-12-01", "stage": "script", "note": "v2: правки 1–3"}]
}
```
`stage`: research → visual → ideas → script → voice → avatar → storyboard → test → final → done.

## brand.json
```json
{
  "palette": {"bg": "#171315", "primary": "#450D20", "secondary": "#79253F", "light": "#F3E8DC", "accent": "#FF496C"},
  "accent_approved": false,
  "fonts": {"display": "Oswald", "hand": "Caveat", "body": "Montserrat", "mono": "JetBrains Mono"},
  "fonts_checked": {"cyrillic": true, "license": "OFL, Google Fonts"},
  "logo": null,
  "avatar_look": "<look id>",
  "voice_id": "<voice id>"
}
```

## ideas.json
```json
[{"id": 8, "title": "…", "hook": "…", "plot": "…", "inspiration": "https://… | гипотеза",
  "goal": "…", "visual": "…", "duration_s": 45, "status": "proposed|chosen|done|rejected", "feedback": "почему"}]
```

## Сценарий
`script_vN.md` — для чтения: варианты хука, текст, факты. `script_vN.json` — для скриптов:
```json
{
  "hooks": [{"id": "h1", "text": "Этот ролик сделала нейросеть.", "chosen": true}],
  "blocks": [{"id": "b1", "text": "Аватар в HeyGen — от {29|двадцати девяти} долларов в месяц."}],
  "facts": [{"claim": "HeyGen Creator — $29/мес", "source": "https://www.heygen.com/pricing", "checked": "2026-11-30"}],
  "duration_estimate_s": 47
}
```
Разметка произношения: `{как видно в субтитрах|как произносит голос}`. Слова из `pronunciation.json` скрипт размечает сам. Голос получает правую часть, субтитры и `words.json` — левую.

Когда размечать: числа (падеж: «от {29|двадцати девяти}»), бренды и латиница, сокращения («{ИИ|И-И}»), омографы, если голос ошибся. Ударение — заглавной буквой или пробой на слух: как HeyGen читает знак ударения U+0301, не проверено.

## audio/words.json
```json
{"source": "voice.wav", "tts": "heygen-voice-1", "voice_id": "…", "duration": 47.2,
 "words": [{"i": 0, "text": "Этот", "start": 0.12, "end": 0.38}]}
```
`text` — слово исходного текста с пунктуацией. `captions.json` — те же слова в формате `Caption` из `@remotion/captions`.

## avatar/segments.json
```json
[{"id": "v1", "start": 0.0, "end": 3.67, "duration": 3.67, "audio": "avatar/v1.wav", "text": "…",
  "clip": "avatar/v1.webm", "clip_duration": 3.68, "service": "heygen", "job": "<video_id>"}]
```

## storyboard/storyboard.json
```json
{"fps": 30, "size": [1080, 1920], "audio": "audio/voice.wav",
 "scenes": [{"id": "s01", "start": 0.0, "end": 3.67, "phrase": "…", "shot": "avatar|motion|broll",
   "avatar": "v1", "layout": "…", "assets": ["a03"], "motion": "mask reveal, stagger 40ms",
   "transition_in": "cut|wipe|zoom", "on_screen": [{"text": "29 $", "at_word": 18}],
   "sfx": [{"asset": "a10", "at": 3.6, "gain_db": -10}], "notes": ""}]}
```

## assets/assets.json
```json
[{"id": "a03", "file": "assets/heygen_logo.svg", "kind": "logo|photo|video|music|sfx|font",
  "source": "https://…", "license": "…", "attribution": "…", "real": true}]
```
Без источника и лицензии материал в монтаж не идёт. `real: false` — сгенерированное изображение, не выдавать за реальное.

## cost.json
```json
{"estimate": [{"service": "heygen-tts", "what": "780 символов", "usd": null, "note": "цена — тариф пользователя", "approved_at": null}],
 "actual": [{"service": "heygen-avatar", "job": "…", "seconds": 12.6, "usd": null}]}
```
