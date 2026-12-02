# Что установить и какие ключи получить

Отдавай пользователю ссылки из этого файла на всё, чего не хватает: что это, зачем, где взять, как задать. Ключи пользователь получает сам (решения 42, 48); в файлы проекта и в git их не пиши — только переменные окружения или `.env` в папке проекта.

Общий файл всех скиллов `kp-*` (исходник — `skills/_shared/references/setup.md`, копии делает `tools/sync_shared.py`).

Проверка среды: в `kp-video` — `python scripts/heygen.py check` (Python, ffmpeg, Node, ключ HeyGen, доступ к API); в остальных скиллах — `python --version`, `node --version`, `ffmpeg -version` по таблице ниже.

## Установка скиллов

Нужен Node.js 22.20+ (требование установщика `skills`; проверено 02.12.2026 на версии 1.10.0). Одна команда ставит все шаги в Claude Code, Codex, OpenCode, Kimi Code и другие агенты, которые найдёт на компьютере:

```
npx skills add nikita98/content-pipeline -g
```

- `-g` — для всех папок пользователя; без него — только в текущую папку проекта.
- Один шаг: `npx skills add nikita98/content-pipeline -g --skill kp-edit`. Шаги работают и по отдельности, но переходят друг к другу, только если стоят рядом; ставь все.
- Обновить: `npx skills update`. Проверить, есть ли обновления: `npx skills check`.
- Без Node 22: скачать репозиторий https://github.com/nikita98/content-pipeline (Code → Download ZIP) и выполнить `python tools/install_skills.py --global`.

Скиллы: `kp` (меню шагов), `kp-competitors` (конкуренты), `kp-video` (идеи, сценарий, озвучка, аватар), `kp-edit` (монтаж). Служебный `kp-bench` обычной установкой не ставится.

## Программы

| Что | Зачем | Где взять | Проверка |
|---|---|---|---|
| Python 3.10+ | скрипты скилла | https://www.python.org/downloads/ (Windows: при установке отметить «Add python.exe to PATH») | `python --version` |
| Node.js 22.20+ | установка скиллов (`npx skills`), Remotion (монтаж), JS-среда для yt-dlp | https://nodejs.org/en/download | `node --version` |
| ffmpeg (с ffprobe) | звук, кадры, проверка ролика | https://ffmpeg.org/download.html; Windows: `winget install Gyan.FFmpeg` (сборки https://www.gyan.dev/ffmpeg/builds/) | `ffmpeg -version` |
| Remotion | монтаж | ставится из шаблона: `npm install` в `<проект>/remotion/` (~300 МБ, плюс ~130 МБ Chrome при первом рендере); https://www.remotion.dev/docs/ | `npm run typecheck` |
| yt-dlp | скачивание роликов конкурентов для разбора | `python -m pip install -U "yt-dlp[default,curl-cffi]"`; https://github.com/yt-dlp/yt-dlp | `python -m yt_dlp --version` |
| Распознавание речи (по желанию) | текст роликов без субтитров (Instagram Reels) | faster-whisper: `python -m pip install faster-whisper`; https://github.com/SYSTRAN/faster-whisper | — |
| Higgsfield CLI (проба) | аватар и озвучка как замена HeyGen — пока проверяется | `npm install -g @higgsfield/cli`, вход `higgsfield auth login`; https://github.com/higgsfield-ai/cli | `higgsfield --version` |

## Ключи и аккаунты

### Перед тем как показать пользователю
Данные ниже устаревают: сервисы меняют меню, цены и условия. Если в строке «Проверено» карточки стоит сегодняшняя дата — бери данные как есть, заново не открывай. Иначе перед показом проверь каждую строку, которую показываешь:
1. Открой ссылки (браузером или HTTP-запросом): страница открывается, а не 404 и не другая страница.
2. Сверь шаги с текущей страницей сервиса или его документацией: названия меню и кнопок, нужен ли вход.
3. Сверь цену и бесплатный объём на официальной странице цен или в справке сервиса, не в обзорах.
4. После проверки поставь в строке «Проверено» сегодняшнюю дату, чтобы до конца дня не проверять снова. Если что-то изменилось — покажи пользователю актуальное, исправь этот файл и скажи владельцу скилла, что поменялось. Не удалось проверить — так и напиши: «не проверено, <дата последней проверки>».

Показывай только ключи, которых не хватает для текущего этапа, — не всю таблицу.

### Сводка

| Ключ | Зачем | Обязателен | Платно |
|---|---|---|---|
| `HEYGEN_API_KEY` | озвучка клоном голоса и аватар | да | да, кредиты API |
| `SCRAPECREATORS_API_KEY` | поиск конкурентов и их просмотров | да, для исследования | 100 кредитов бесплатно, дальше платно |
| `YOUTUBE_API_KEY` | YouTube без расхода кредитов ScrapeCreators | нет | бесплатная квота |
| `PIXABAY_API_KEY` | стоковые видео и фото для перебивок | нет | бесплатно |
| `PEXELS_API_KEY` | стоковые видео и фото для перебивок | нет | бесплатно; выдача ключей приостановлена |
| `APIFY_TOKEN` | запасной поиск конкурентов, скриптом не используется | нет | $5 в месяц бесплатно |

### HeyGen — `HEYGEN_API_KEY`
| | |
|---|---|
| Зачем | Озвучка сценария клоном голоса и аватар с синхронными губами (скилл kp-video, разделы 6–7). Без ключа ролик не собрать. |
| Как получить | 1. Войти на https://app.heygen.com. 2. Открыть страницу ключей https://platform.heygen.com/api-keys (в приложении: значок Developers слева → API keys). 3. Создать ключ и сразу сохранить — повторно его не показывают, только перевыпуск. |
| Оплата | Кредиты API покупаются отдельно от подписки HeyGen (Creator, Pro и др.), в долларах; бесплатных кредитов API с февраля 2026 нет. Минимальная сумма и цена — на https://app.heygen.com/developers/api (раздел цен), в справке не указаны. Справка: https://help.heygen.com/en/articles/10060327-heygen-api-pricing-credits-explained |
| Документация | https://developers.heygen.com/docs/api-key |
| Проверено | 01.12.2026: ключ владельца работает (`heygen.py check`, `voices`, `looks` — бесплатные запросы); кредитов API на аккаунте нет. Шаги — по документации и справке (обновлена 09.11.2026). |

### ScrapeCreators — `SCRAPECREATORS_API_KEY`
| | |
|---|---|
| Зачем | Поиск аккаунтов и роликов конкурентов в Instagram, TikTok, YouTube с просмотрами и датами (скилл kp-competitors, `competitors.py`). |
| Как получить | 1. Зарегистрироваться на https://app.scrapecreators.com (карта не нужна). 2. Скопировать ключ в личном кабинете. 3. Проверить баланс: `python scripts/competitors.py credits` (кредиты не тратит). |
| Оплата | 100 кредитов при регистрации (баланс нового аккаунта владельца 30.11.2026; на сайте и в документации сумма не названа), 1 кредит за запрос; дальше — пакеты на сайте. |
| Документация | https://docs.scrapecreators.com |
| Проверено | 30.11.2026: ключ владельца, баланс 100 после регистрации; 01.12.2026 запросы работают. |

### YouTube Data API — `YOUTUBE_API_KEY`
| | |
|---|---|
| Зачем | Поиск Shorts и каналов YouTube бесплатно, без кредитов ScrapeCreators. Необязателен: без него YouTube идёт через ScrapeCreators. |
| Как получить | 1. Войти на https://console.cloud.google.com. 2. Создать проект: выбор проекта вверху → New Project → Create; выбрать его. 3. Включить API: https://console.cloud.google.com/apis/library/youtube.googleapis.com → Enable. 4. Ключ: https://console.cloud.google.com/apis/credentials → Create credentials → API key. 5. Желательно: Edit API key → API restrictions → Restrict key → открыть список Select APIs, промотать его вниз до конца и отметить последний пункт — YouTube Data API v3 → OK → Save. |
| Оплата | Бесплатная квота в сутки (поиск дороже остальных запросов) — объём проверить на https://developers.google.com/youtube/v3/getting-started |
| Если не работает | `competitors.py` проверяет ключ перед работой и при отказе переходит на ScrapeCreators. Ответ `403 ACCESS_DENIED` (Permission denied on the service) при включённом API — в ограничениях ключа выбран другой API: открыть ключ в Credentials, в Selected APIs должен быть YouTube Data API v3. |
| Проверено | 01.12.2026: шаги пройдены владельцем; первый раз ключ был ограничен Analytics Hub API (403), после исправления поиск Shorts и каналов работает. |

### Pixabay — `PIXABAY_API_KEY`
| | |
|---|---|
| Зачем | Бесплатные стоковые видео и фото для перебивок (скилл kp-edit, `stock.py`). Вертикальных видео мало — часто берутся горизонтальные с кадрированием. |
| Как получить | 1. Зарегистрироваться и войти на https://pixabay.com. 2. Открыть https://pixabay.com/api/docs/ — ключ показан в тексте, в описании параметра `key`. |
| Оплата | Бесплатно; 100 запросов в минуту. |
| Проверено | 01.12.2026: ключ получен владельцем, поиск и скачивание работают. |

### Pexels — `PEXELS_API_KEY`
| | |
|---|---|
| Зачем | Второй бесплатный сток видео и фото, больше вертикальных видео. Необязателен: хватает Pixabay. |
| Как получить | Сейчас никак: на https://www.pexels.com/api/ написано, что выдача новых ключей приостановлена. Когда возобновят — войти, Get Started на той же странице, ключ выдаётся сразу. |
| Оплата | Бесплатно; 200 запросов в час, 20 000 в месяц. |
| Проверено | 01.12.2026: выдача приостановлена (текст страницы). |

### Apify — `APIFY_TOKEN`
| | |
|---|---|
| Зачем | Запасной поиск конкурентов (решение 45), если ScrapeCreators недоступен. Скриптом скилла не используется. |
| Как получить | 1. Зарегистрироваться на https://console.apify.com. 2. Settings → API & Integrations: https://console.apify.com/settings/integrations. 3. Скопировать токен (показывается один раз после создания). |
| Оплата | $5 в месяц бесплатно, без переноса. |
| Проверено | 30.11.2026: токен владельца работает. |

### Как задать ключ
- Файл `.env` в папке проекта или в корне репозитория, строки `ИМЯ=<ключ>`: `heygen.py`, `competitors.py` и `stock.py` читают его сами (`--env <путь>` — другой файл). `.env` не коммитить.
- Или переменная окружения: на сессию PowerShell `$env:HEYGEN_API_KEY = "<ключ>"`; постоянно в Windows `setx HEYGEN_API_KEY "<ключ>"` и новый терминал; в macOS строка `export HEYGEN_API_KEY="<ключ>"` в `~/.zshrc`.
- Ключ, присланный в чате, сам запиши в `.env` и не повторяй его в ответах.

## Музыка и звуки

Скачиваются вручную или браузером, после «да» пользователя (`additions.md` скилла kp-edit, раздел 10). Лицензию проверяй на странице трека.
- YouTube Audio Library — https://studio.youtube.com → «Фонотека» (нужен канал YouTube).
- Pixabay Music — https://pixabay.com/music/, звуки — https://pixabay.com/sound-effects/ (через API не отдаются).
- Freesound — https://freesound.org (лицензии разные, у CC BY — атрибуция).

## Шрифты

Google Fonts с кириллицей (Oswald, Caveat, Montserrat, JetBrains Mono) шаблон Remotion загружает сам, отдельно ставить не нужно. Каталог — https://fonts.google.com/?subset=cyrillic.
