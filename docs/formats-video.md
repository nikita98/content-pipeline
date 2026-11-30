# Форматы файлов: видео (шаги 7–12)

Черновик 30.11.2026. Основа — скилл reels-motion-studio (решение 26). Описывает, что каждый шаг читает и пишет в папке клиента. Одинаково для обеих сред (решение 31): агент на компьютере клиента и агенты на нашем сервере с интерфейсом в Telegram.

Открыто: делим ли видео на скиллы kp-script … kp-qa или оставляем один скилл — форматы от этого не зависят.

## Общие правила
- Имена папок и файлов внутри видео — латиницей, без пробелов: их читают скрипты, ffmpeg и Remotion. Тексты внутри — UTF-8.
- Время — в секундах с тремя знаками (`12.345`), от начала итоговой дорожки речи.
- Версии не перезаписываются: `script_v1.md`, `script_v2.md`. Утверждённая версия указана в `progress.json`.
- Синтетическое изображение или видео помечается в `assets.json` (`real: false`) и не выдаётся за реальное.
- Деньги: перед каждым платным вызовом — запись в `cost.json` и остановка «да с суммой». Цены появятся после платных тестов стенда (решение 28).

## Папка клиента
```
<client>/
  00_passport/           паспорт (шаг 0)
    passport.md          ниша, продукт, аудитория, голос, запреты
    brand.json           палитра, шрифты, логотип — см. ниже
    voice/               consent.pdf, voice_ref.wav, voice.json (id клона и сервис)
    avatar/              фото, consent.pdf, avatar.json (id аватара и сервис)
    platforms.json       площадки клиента и их настройки
  01_competitors/        шаг 1
  02_research/           шаг 2
  03_ideas/              шаг 3, банк идей
  db/                    локальная база клиента (решение 29, формат открыт)
  videos/
    2026-12-01_<slug>/   один ролик — одна папка, разметка ниже
```
Имена `00_passport` и т.д. заменяют «00_паспорт» из `steps.json` — проверить остальные шаги и поправить, если решение примем.

## Папка ролика
```
videos/<date>_<slug>/
  progress.json          этап, остановки A–E, утверждённые версии
  brief.json             что снимаем: идея, площадки, режим, длительность
  script/                шаг 7
  audio/                 шаг 7–9: запись или синтез, таймкоды слов
  footage/               своя съёмка (сырые файлы)
  storyboard/            шаг 8
  assets/                фото, логотипы, видео, музыка, SFX
  avatar/                шаг 9: отрезки аудио и клипы аватара
  edit/                  шаг 11: проект Remotion, тестовые рендеры
  out/                   итоговые файлы
  qa/                    шаг 12: отчёты и кадры
  cost.json              оценка и факт затрат
```

## Режимы ролика (`brief.json` → `mode`)
| mode | Речь | Картинка | Платно |
|---|---|---|---|
| `own` | запись эксперта | своя съёмка + моушн-дизайн | нет |
| `own_avatar` | запись эксперта | своя съёмка + вставки аватара на его голос | аватар |
| `synthetic` | клон голоса (TTS) | аватар + моушн-дизайн | TTS и аватар |

Основной режим — `own` (решение 27). Аватар — альтернатива.

## Файлы

### progress.json
```json
{
  "video_id": "2026-12-01_hook-ai",
  "mode": "own",
  "stage": "storyboard",
  "checkpoints": {
    "A": {"status": "approved", "at": "2026-12-01T10:20", "what": "idea 03_ideas#17, brand.json v1"},
    "B": {"status": "approved", "at": "...", "file": "script/script_v2.md"},
    "C": {"status": "pending"},
    "D": {"status": "pending"},
    "E": {"status": "pending"}
  },
  "log": [{"at": "...", "stage": "script", "note": "v2: правки 1–4 от клиента"}]
}
```
Остановки: A — идея и визуальная система; B — сценарий; C — озвучка (в режиме `own` — чистка записи); D — тест моушн-дизайна 8–12 с; E — финальный ролик. Агент продолжает с `stage`, уже утверждённое не переспрашивает.

### brief.json
```json
{
  "idea_ref": "03_ideas#17",
  "title": "…",
  "platforms": ["reels", "shorts", "tiktok"],
  "aspect": ["9:16"],
  "mode": "own",
  "target_duration_s": [40, 60],
  "fps": 30,
  "references": ["db:ref#112", "https://…"],
  "cta": null
}
```
`cta` — только по согласованию, по умолчанию `null`.

### script/
- `script_vN.md` — текст для человека: хук (2–3 варианта, выбранный отмечен), блоки, вывод.
- `script_vN.json` — то же для скриптов:
```json
{
  "hooks": [{"id": "h1", "text": "…", "chosen": true}],
  "blocks": [{"id": "b1", "text": "…", "role": "hook|point|example|outro", "avatar": false}],
  "facts": [{"claim": "…", "source": "https://…", "checked": "2026-12-01"}],
  "stress": {"Remotion": "Рэ+мошн"}
}
```
`facts` — каждая цифра, дата, цитата со ссылкой. `stress` — словарь произношения брендов и сложных слов для TTS.

### audio/
| Файл | Откуда |
|---|---|
| `raw.wav` | запись эксперта (`own`, `own_avatar`) или ответ TTS одним вызовом (`synthetic`) |
| `clean.wav` | после чистки шума, пауз и дублей; единственная дорожка речи для монтажа |
| `edl.json` | что вырезано из `raw.wav`: `[{"from": 3.120, "to": 3.870, "why": "pause|filler|retake"}]` |
| `words.json` | таймкоды слов по `clean.wav` |
| `loudness.json` | замер громкости `clean.wav` |
| `tts_request.json` | `synthetic`: сервис, голос, текст, настройки, id задачи |

`words.json`:
```json
{"source": "clean.wav", "asr": "gigaam-v3", "words": [{"w": "Привет", "start": 0.120, "end": 0.480, "conf": 0.97}]}
```
Один формат слов со стендом (`skills/kp-bench`).

### storyboard/
`storyboard.json` — сцены, привязанные к словам; `storyboard.md` — та же таблица для человека.
```json
{
  "fps": 30, "size": [1080, 1920],
  "scenes": [{
    "id": "s01", "start": 0.000, "end": 2.400,
    "phrase": "…",
    "shot": "avatar|footage|motion|broll",
    "layout": "…",
    "assets": ["a03", "a07"],
    "motion": "mask reveal + stagger 40ms",
    "transition_in": "cut|wipe|zoom",
    "on_screen_text": [{"text": "90%", "at_word": 5}],
    "sfx": ["whoosh_01"],
    "notes": ""
  }]
}
```
`at_word` — индекс слова в `words.json`: крупные цифры появляются в момент произнесения.

### assets/assets.json
```json
[{"id": "a03", "file": "assets/a03_logo.png", "kind": "logo|photo|video|music|sfx|font",
  "source": "https://…", "license": "…", "attribution": "…", "real": true, "cutout": true}]
```
Без лицензии и источника ассет в монтаж не идёт. Целые скриншоты сайтов — только как осознанный приём (`notes`).

### avatar/
- `segments.json` — какие отрезки идут аватаром: `[{"id": "v1", "start": 0.000, "end": 3.200, "audio": "avatar/v1.wav", "clip": "avatar/v1.mp4", "service": "heygen", "job": "…"}]`.
- Отрезки режутся из `clean.wav` по паузам, без изменения скорости; речь заново не генерируется.
- Ориентир: аватар ~30 % экранного времени — хук, переходы, финал.

### edit/
- Проект Remotion (шаблон — из `assets/` скилла), `props.json` собирается из `storyboard.json`, `words.json`, `brand.json`.
- `test_vN.mp4` — тест 8–12 с для остановки D.

### out/
| Файл | Что |
|---|---|
| `final_vN_9x16.mp4` | 1080×1920, H.264 + AAC |
| `final_vN_16x9.mp4` | если нужен YouTube |
| `subs_vN.srt` | субтитры по словам |
| `cover_vN.png` | обложка |
| `caption.md` | черновик текста под пост (дальше — шаг 5 kp-copy) |

Вместе с роликом сохраняются `clean.wav`, `words.json`, сценарий и проект — они уже лежат в папке ролика.

### qa/
- `report.json` — список проверок: `[{"check": "duration|resolution|loudness|safe_zone|subs|lipsync|spelling|contrast", "ok": true, "value": "…", "fix": "…"}]`.
- `report.md` — то же для человека.
- `contact_sheet.png` — кадры с шагом 1 с, `safe_zone.png` — кадры с наложенной сеткой зон (в итоговый ролик сетка не попадает).

### cost.json
```json
{"estimate": [{"service": "heygen", "what": "аватар 3 отрезка, 14 с", "usd": null, "approved_at": null}],
 "actual": [{"service": "heygen", "job": "…", "usd": null}]}
```
`usd` — после платных тестов стенда (решение 28).

## brand.json
```json
{
  "palette": {"bg": "#171315", "primary": "#450D20", "secondary": "#79253F", "light": "#F3E8DC", "accent": "#FF496C", "accent_approved": false},
  "fonts": {"display": "…", "hand": "…", "body": "Montserrat", "mono": "…"},
  "fonts_checked": {"cyrillic": false, "license": false},
  "logo": "00_passport/logo.svg",
  "version": 1
}
```
Палитра по умолчанию — сгенерированная, клиент выбирает из вариантов по превью (решение 30).
