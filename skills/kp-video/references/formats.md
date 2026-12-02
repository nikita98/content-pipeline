# Файлы проекта и ролика

Общий файл всех скиллов `kp-*` (исходник — `skills/_shared/references/`, копии делает `tools/sync_shared.py`). Какой скилл пишет какой файл — `project.md`, «Шаги и скиллы».

Имена папок и файлов — латиницей без пробелов (их читают ffmpeg, Remotion и скрипты). Тексты — UTF-8. Время — секунды с тремя знаками от начала `voice.wav`. Версии не перезаписываются: `_v1`, `_v2`.

## Папка проекта
```
<project>/
  brief.md               ниша, аудитория, цель роликов, площадки, ограничения, id голоса и аватара HeyGen,
                         строка «Правила удержания: да|нет»
  preferences.md         память о правках пользователя
  brand.json             визуальная система
  setup/                 страница настроек (setup_page.py prepare): index.html, options.json; settings.json — последний выбор
  pronunciation.json     словарь произношения брендов: {"HeyGen": "Хэйджен"}
  competitors.json       утверждённый список конкурентов (kp-competitors)
  research.md            разбор конкурентов и референсов (kp-competitors; таблица выбросов — его competitors.md)
  refs/<slug>/           ролик-образец, rhythm.json, rhythm.md, frames/ (kp-competitors)
  ideas.json             банк идей с отзывами пользователя
  remotion/              один проект Remotion на все ролики (копия assets/remotion-template из kp-edit):
                         videos.json — реестр роликов, public/<video_id>/ — данные ролика (кладёт npm run sync)
  videos/<YYYY-MM-DD>_<slug>/
```

## Папка ролика
```
videos/<date>_<slug>/
  progress.json          этап, контрольные точки A–E, утверждённые версии, журнал
  report.md              отчёт по итогам ролика
  script/                script_vN.md, script_vN.json
  audio/                 voice.wav, tts_request.json, tts_response.json, words.json, captions.json,
                         probe.json, probe_N.wav
  avatar/                segments.json, v1.wav, v1.mp4|webm …
  storyboard/            storyboard.md, storyboard.json
  assets/                материалы, assets.json, stock_candidates.json
  out/                   test_vN.mp4, final_vN.mp4
  qa/                    report.json, report.md, contact_sheet.png, safe_zone.png
```

## progress.json
```json
{
  "video_id": "2026-12-01_skolko-stoit-rolik",
  "stage": "voice",
  "mode": "full",
  "checkpoints": {
    "A": {"status": "approved", "at": "2026-12-01", "what": "идея #8, brand.json v1"},
    "B": {"status": "approved", "at": "2026-12-01", "file": "script/script_v2.json"},
    "C": {"status": "pending"},
    "D": {"status": "pending"},
    "E": {"status": "pending"}
  },
  "log": [{"at": "2026-12-01T14:05", "stage": "script", "note": "v2: правки 1–3"}]
}
```
`log` — запись при каждом переходе этапа и правке, время до минут: по нему отчёт считает, сколько занял этап.
`stage`: research → visual → ideas → script → voice → avatar → storyboard → test → final → done.
`mode`: `full` — с исследования; `topic` — тема задана пользователем, без банка идей; `fast` — по готовому сценарию пользователя, начинается со `script` (`additions.md` скилла kp-video, раздел 1); `edit` — монтаж запущен отдельно по материалам пользователя (`kp-edit`), начинается со `storyboard`. Пропущенная точка — `"status": "skipped"`.

## brand.json
```json
{
  "palette": {"bg": "#171315", "primary": "#450D20", "secondary": "#79253F", "light": "#F3E8DC", "accent": "#FF496C"},
  "accent_approved": false,
  "fonts": {"display": "Oswald", "hand": "Caveat", "body": "Montserrat", "mono": "JetBrains Mono"},
  "fonts_checked": {"cyrillic": true, "license": "OFL, Google Fonts"},
  "logo": null,
  "avatar_look": "<look id>",
  "voice_id": "<voice id>",
  "font_weights": {"display": ["400","500","700"], "hand": ["400","700"], "body": ["400","600","800"], "mono": ["400","700"]},
  "kit": {
    "captions":   {"enabled": true, "font": "display", "weight": 700, "size": 84, "uppercase": true, "color": "light", "highlight": "accent", "stroke": "bg", "stroke_px": 10, "bottom_px": 40, "combine_ms": 800, "hold_ms": 600},
    "intro":      {"enabled": false, "duration": 1.0, "title": "", "subtitle": "", "logo": true, "bg": "bg", "color": "light", "sfx": null},
    "outro":      {"enabled": false, "duration": 2.0, "title": "", "subtitle": "", "logo": true, "bg": "bg", "color": "light", "sfx": null},
    "author_tag": {"enabled": false, "name": "", "role": "", "from": 0.5, "duration": 3.5, "position": "top", "bg": "primary", "color": "light", "accent": "accent"},
    "transition": {"enabled": true, "duration": 0.5, "colors": ["accent","primary","bg"], "sfx": null, "gain_db": -10},
    "avatar":     {"layout": "full", "zoom": 1.0, "focus_x": 0.5, "focus_y": 0.35, "circle_px": 560, "border": "light"}
  }
}
```
`kit` — бренд-кит серии; все поля необязательные, выше — значения по умолчанию. Цвета — роль из `palette` или HEX; пути `logo` и `sfx` — от папки `brand.json`. Переопределение для одного ролика — `kit` в записи ролика в `remotion/videos.json`.

## competitors.json
```json
{"niche": "…", "queries": ["нейросети для контента"], "updated": "2026-12-02",
 "accounts": [{"platform": "instagram|tiktok|youtube", "handle": "oireels", "url": "https://…",
   "followers": 120000, "lang": "ru", "why": "та же аудитория, ролики про …",
   "source": "search-accounts|search-videos|пользователь", "status": "proposed|approved|rejected"}]}
```
`status: approved` — аккаунт утвердил пользователь; по ним `account-videos` и таблица выбросов. Аккаунты, которые назвал пользователь, — `source: "пользователь"`, утверждены сразу.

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
Хук хранится только в `hooks[]`: озвучка ставит выбранный хук перед блоками, поэтому первый блок начинается с фразы после хука. Повтор хука в начале первого блока `heygen.py tts` не пропустит (с `--dry-run` — предупреждение). До точки B хук не выбран (`chosen` у всех `false`): `tts --dry-run` показывает объём для каждого варианта.

Разметка произношения: `{как видно в субтитрах|как произносит голос}`. Слова из `pronunciation.json` скрипт размечает сам. Голос получает правую часть, субтитры и `words.json` — левую.

Когда размечать: числа (падеж: «от {29|двадцати девяти}»), бренды и латиница, сокращения («{ИИ|И-И}»), омографы, если голос ошибся. Ударение — заглавной буквой или пробой на слух: как HeyGen читает знак ударения U+0301, не проверено.

## audio/words.json
```json
{"source": "voice.wav", "tts": "heygen-voice-1", "voice_id": "…", "duration": 47.2,
 "speed": 1.0, "expressiveness_boost": 1.0,
 "words": [{"i": 0, "text": "Этот", "start": 0.12, "end": 0.38}]}
```
`text` — слово исходного текста с пунктуацией. `captions.json` — те же слова в формате `Caption` из `@remotion/captions`.

## avatar/segments.json
```json
[{"id": "v1", "start": 0.0, "end": 3.67, "duration": 3.67, "audio": "avatar/v1.wav", "text": "…",
  "clip": "avatar/v1.webm", "clip_duration": 3.68, "service": "heygen", "job": "<video_id>",
  "look": null, "motion_prompt": null, "engine": null}]
```
`look`, `motion_prompt`, `engine` перекрывают общие `--look`, `--motion-prompt`, `--engine` команды `heygen.py avatar`; `null` — взять общий.

## audio/probe.json
```json
{"source": "block 1", "text": "<размеченный текст>", "tts_text": "<текст для голоса>",
 "voice_id": "…", "model": "heygen-voice-1", "language": "ru",
 "variants": [{"n": 1, "speed": 1.0, "expressiveness_boost": 1.0, "audio": "probe_1.wav", "duration": 7.9},
              {"n": 2, "speed": 1.1, "expressiveness_boost": 0.6, "audio": "probe_2.wav", "duration": 7.2}],
 "chosen": null}
```
Параметр, который не передавался (например, `expressiveness_boost` у professional-голоса), — `null`.

## storyboard/storyboard.json
```json
{"fps": 30, "size": [1080, 1920], "audio": "audio/voice.wav",
 "music": {"asset": "a12", "under_speech_db": -22, "pause_db": -9, "fade_ms": 400, "loop": true},
 "cover": {"text": "Хук с *акцентом*", "avatar": "v1", "at": 1.2, "image": null, "zoom": 1.2},
 "scenes": [{"id": "s01", "start": 0.0, "end": 3.67, "phrase": "…", "shot": "avatar|motion|broll",
   "avatar": "v1", "layout": "…", "assets": ["a03"], "motion": "mask reveal, stagger 40ms",
   "transition_in": "cut|wipe|zoom", "on_screen": [{"text": "29 $", "at_word": 18}],
   "sfx": [{"asset": "a10", "at": 3.6, "gain_db": -10}], "notes": "",
   "avatar_layout": "full|bottom|circle|card|hidden", "captions": true}]}
```
Уровни в дБ — относительно голоса. `transition_in: "brand"` — фирменный переход из `kit`. `captions: false` скрывает субтитры в сцене. `cover` — обложка (`npm run cover`): текст хука, `*слово*` — акцентом, кадр аватара на секунде `at`.

## assets/assets.json
```json
[{"id": "a03", "file": "assets/heygen_logo.svg", "kind": "logo|photo|video|music|sfx|font",
  "source": "https://…", "license": "…", "attribution": "…", "real": true}]
```
Без источника и лицензии материал в монтаж не идёт. Сток пишет сюда `stock.py download`; кандидаты поиска — `assets/stock_candidates.json`. `real: false` — сгенерированное изображение, не выдавать за реальное.

## refs/<slug>/rhythm.json
```json
{"video": "ref.mp4", "duration": 10.5, "threshold": 0.2, "min_gap": 0.2,
 "subs": "ref.ru.vtt", "has_audio": true,
 "summary": {"plans": 6, "mean_s": 1.75, "median_s": 1.75, "min_s": 0.8, "max_s": 2.5,
             "plans_in_first_3s": 2, "cuts_in_first_3s": 1},
 "plans": [{"n": 1, "start": 0.0, "end": 2.0, "duration": 2.0, "frame": "frames/001.jpg",
            "type": "?", "text": "…",
            "sound": {"label": "тишина|тихо|звук|нет звука", "rms_db": -21.1, "active_ratio": 1.0, "speech": true}}]}
```
`type` скрипт ставит «?», агент вписывает `avatar|motion|broll|text` по кадрам. `speech` — `true` только при тексте субтитров, иначе `null`.

## preferences.md
```
# Предпочтения: <проект>

## Правила
- Субтитры не крупнее 64 px — 2026-12-03, повторилось в 2 роликах.

## Журнал
### 2026-12-01 · 2026-12-01_skolko-stoit-rolik
- Поправил: хук длиннее 6 слов → сократить.
- Понравилось: переход «маска по линии» в 0:12.
- Вывод: хуки до 6 слов.
```
Агент читает файл перед роликом; дописывает журнал после правок на точке и в конце ролика; повторившуюся правку переносит в «Правила».

## report.md
```
# Отчёт: <video_id>
Файл: out/final_v1.mp4 (47,2 с, 1080×1920, 30 fps); обложка: out/cover_v1.png
## Этапы
| Этап | Начало | Конец | Заняло | Версий |
## Проверено скриптом (qa/report.md)
## Проверено глазами
## Не проверено
## Замены и ограничения
```
