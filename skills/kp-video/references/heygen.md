# HeyGen: озвучка и аватар

Проверено по документации 30.11.2026 (developers.heygen.com, API v3). Перед первым использованием в проекте сверить с документацией: API меняется.

## Доступ
- Ключ API: настройки HeyGen → API, переменная окружения `HEYGEN_API_KEY`. Заголовок `x-api-key`.
- Оплата по ключу API идёт отдельно от тарифа сайта (по README `heygen-com/skills`); MCP HeyGen (`https://mcp.heygen.com/mcp/v1/`, вход через OAuth) тратит кредиты тарифа сайта. Цен за минуту в документации нет — смотреть на странице цен в кабинете HeyGen и записывать в `cost.json`.
- Официальные скиллы `heygen-com/skills` (MIT) идут через Video Agent и не умеют аватар по готовому аудио — для нашего пути не подходят. Video Agent вместо монтажа не используем.

## Голоса и аватары
- Свои голоса: `GET /v3/models/audio/voices?type=private` → `voice_id`, `mode` (instant / professional), `status` (нужен ACTIVE). Скрипт: `heygen.py voices`.
- Аватары: `GET /v3/avatars/looks?ownership=private` → `id` (это `avatar_id`), `avatar_type`, `preferred_orientation`, `supported_api_engines`. Скрипт: `heygen.py looks`.

## Озвучка (TTS)
`POST /v3/models/audio/tts` — https://developers.heygen.com/docs/reference/generate-model-speech
- Поля: `voice_id`, `text` (1–10 000 символов), `model` (`heygen-voice-1` по умолчанию), `language` (`ru`), `with_timestamps: true`, `speed` (0.75–1.25). Без `output_format` — WAV, моно, 44,1 кГц.
- Ответ: `data.audio_url`, `data.duration`, `data.original_characters[]` и `data.original_words[]` (`text`, `start_time`, `end_time`, секунды).
- Есть поле `pronunciation_dictionary` — формат не проверяли; пока произношение задаём разметкой в тексте.
- Ограничение: 30 запросов в минуту.

Скрипт `heygen.py tts` собирает текст из выбранного хука и блоков, применяет разметку и словарь, без `--yes` только показывает текст и объём. С `--yes` сохраняет `voice.wav`, `tts_response.json`, `words.json` (слова исходного текста с таймкодами) и `captions.json`.

## Аватар по готовому аудио
1. Загрузка аудио: `POST /v3/assets` (multipart, поле `file`; WAV/MP3 до 50 МБ) → `data.asset_id`.
2. Создание: `POST /v3/videos` — https://developers.heygen.com/docs/reference/create-video
   `{"type": "avatar", "avatar_id": "<look id>", "audio_asset_id": "…", "aspect_ratio": "9:16", "resolution": "1080p"}`
   - `output_format: "webm"` — прозрачный фон, только у аватаров, обученных с отделением фона (matting); иначе ошибка «does not support webm output».
   - `engine`: `avatar_iv` (по умолчанию), `avatar_v`, `avatar_iii`, `heygen-avatar-6`; какие поддерживает аватар — `supported_api_engines`.
   - Аудио до 10 минут. Аватар — 25 кадров/с; ролик — 30: на стыках сверяем длительность.
   - На тарифе Creator через OAuth/MCP разрешение ограничено 1080p; на бесплатном — 720p.
3. Статус: `GET /v3/videos/{video_id}` → `data.status` (pending / processing / completed / failed), `data.video_url` (ссылка временная), `failure_message`.

Скрипт: `heygen.py avatar --segments avatar/segments.json --look <id> [--webm] --yes` — загружает отрезки, ждёт, скачивает клипы, пишет их длительность в `segments.json`.

## Логотип HeyGen
Документация API не описывает водяной знак на платных тарифах. Бесплатный тариф сайта — видео с водяным знаком. Перед обещанием «без логотипа» — сделать один короткий клип и посмотреть.

## Ошибки
Формат: `{"error": {"code", "message", "param", "request_id"}}`. Частые: `insufficient_credit` (402) — нет кредитов API; `rate_limit_exceeded` (429); `avatar_not_found`, `voice_not_found` (404); `voice_not_ready` (409).
