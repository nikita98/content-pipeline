# Что установить и какие ключи получить

Отдавай пользователю ссылки из этого файла на всё, чего не хватает: что это, зачем, где взять, как задать. Ключи пользователь получает сам (решения 42, 48); в файлы проекта и в git их не пиши — только переменные окружения или `.env` в папке проекта.

Проверка среды: `python scripts/heygen.py check` (Python, ffmpeg, Node, ключ HeyGen, доступ к API).

## Программы

| Что | Зачем | Где взять | Проверка |
|---|---|---|---|
| Python 3.10+ | скрипты скилла | https://www.python.org/downloads/ (Windows: при установке отметить «Add python.exe to PATH») | `python --version` |
| Node.js 20+ | Remotion (монтаж), JS-среда для yt-dlp | https://nodejs.org/en/download | `node --version` |
| ffmpeg (с ffprobe) | звук, кадры, проверка ролика | https://ffmpeg.org/download.html; Windows: `winget install Gyan.FFmpeg` (сборки https://www.gyan.dev/ffmpeg/builds/) | `ffmpeg -version` |
| Remotion | монтаж | ставится из шаблона: `npm install` в `<проект>/remotion/` (~300 МБ, плюс ~130 МБ Chrome при первом рендере); https://www.remotion.dev/docs/ | `npm run typecheck` |
| yt-dlp | скачивание роликов конкурентов для разбора | `python -m pip install -U "yt-dlp[default,curl-cffi]"`; https://github.com/yt-dlp/yt-dlp | `python -m yt_dlp --version` |
| Распознавание речи (по желанию) | текст роликов без субтитров (Instagram Reels) | faster-whisper: `python -m pip install faster-whisper`; https://github.com/SYSTRAN/faster-whisper | — |
| Higgsfield CLI (проба) | аватар и озвучка как замена HeyGen — пока проверяется | `npm install -g @higgsfield/cli`, вход `higgsfield auth login`; https://github.com/higgsfield-ai/cli | `higgsfield --version` |

## Ключи и аккаунты

| Переменная | Сервис | Нужен | Где получить |
|---|---|---|---|
| `HEYGEN_API_KEY` | HeyGen — клон голоса, озвучка, аватар | да, для озвучки и аватара | Регистрация https://app.heygen.com; ключ: Settings → API (инструкция https://developers.heygen.com/docs/api-key). Ключ показывается один раз — сразу сохранить. Тарифы https://www.heygen.com/pricing |
| `SCRAPECREATORS_API_KEY` | ScrapeCreators — поиск конкурентов и просмотры (Instagram, TikTok, YouTube) | да, для исследования | Регистрация и ключ: https://app.scrapecreators.com (100 кредитов без карты, проверено 30.11.2026). Документация https://docs.scrapecreators.com |
| `YOUTUBE_API_KEY` | YouTube Data API v3 — YouTube без расхода кредитов ScrapeCreators | нет | Google Cloud: создать проект, включить API https://console.cloud.google.com/apis/library/youtube.googleapis.com, ключ — https://console.cloud.google.com/apis/credentials → Create credentials → API key. Инструкция https://developers.google.com/youtube/v3/getting-started |
| `PEXELS_API_KEY` | Pexels — сток видео и фото для перебивок | нет | Заявка https://www.pexels.com/api/, ключ — https://www.pexels.com/api/new/ (после входа) |
| `PIXABAY_API_KEY` | Pixabay — сток видео и фото | нет | Войти на https://pixabay.com, ключ показан в тексте https://pixabay.com/api/docs/ (параметр `key`) |
| `APIFY_TOKEN` | Apify — запасной поиск конкурентов (решение 45); скриптом скилла не используется | нет | https://console.apify.com/settings/integrations (Settings → API & Integrations) |

Как задать ключ:
- на сессию PowerShell: `$env:HEYGEN_API_KEY = "<ключ>"`;
- постоянно (Windows): `setx HEYGEN_API_KEY "<ключ>"` и открыть новый терминал;
- macOS: строка `export HEYGEN_API_KEY="<ключ>"` в `~/.zshrc`;
- или файл `.env` в папке проекта или в корне репозитория: строки `ИМЯ=<ключ>` — `competitors.py` и `stock.py` читают его сами (`--env <путь>` — другой файл).

## Музыка и звуки

Скачиваются вручную или браузером, после «да» пользователя (`additions.md`, раздел 10). Лицензию проверяй на странице трека.
- YouTube Audio Library — https://studio.youtube.com → «Фонотека» (нужен канал YouTube).
- Pixabay Music — https://pixabay.com/music/, звуки — https://pixabay.com/sound-effects/ (через API не отдаются).
- Freesound — https://freesound.org (лицензии разные, у CC BY — атрибуция).

## Шрифты

Google Fonts с кириллицей (Oswald, Caveat, Montserrat, JetBrains Mono) шаблон Remotion загружает сам, отдельно ставить не нужно. Каталог — https://fonts.google.com/?subset=cyrillic.
