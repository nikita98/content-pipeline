# Поиск конкурентов по данным площадок

Скрипт: `scripts/competitors.py` (Python 3.10+, только stdlib). На Windows — `python`, на macOS — `python3`. Результат сравнения сервисов: `bench/results/kp-competitors/2026-11-30/summary.md`.

## Какой сервис и почему

- **ScrapeCreators** — основной. Один ключ в заголовке `x-api-key`, синхронный ответ за 3–15 с, 1 кредит за запрос, Instagram, TikTok, YouTube и Threads в одном API. Возвращает просмотры и даты роликов (Threads — лайки, без просмотров).
- **YouTube Data API v3** — для YouTube, если у пользователя есть ключ `YOUTUBE_API_KEY`: бесплатно, без расхода кредитов ScrapeCreators. Без ключа скрипт берёт YouTube через ScrapeCreators. Ключ проверяется одним запросом (1 единица квоты) перед работой: если Google отказал (403, квота, неверный ключ), скрипт пишет причину и переходит на ScrapeCreators. Ответ `403 ACCESS_DENIED Permission denied on the service` при включённом API — в ограничениях ключа выбран другой API (01.12.2026 у владельца был Analytics Hub API); исправление — `setup.md`, карточка YouTube. У ScrapeCreators поиск Shorts с `sortBy=popular` пуст — скрипт берёт выдачу по релевантности и сортирует по просмотрам сам.
- **Apify** — запасной вариант (в скрипт не включён): бесплатные $5 в месяц, но запуск 11–67 с, у каждой площадки свой актор со своей ценой и схемой. Подробности — в summary.md.
- Popsters и LiveDune не подходят: у Popsters нет API, у LiveDune API на тарифе Agency.

## Ключи

Скрипт читает ключи из окружения или из `.env` (`--env путь`; по умолчанию `.env` в текущей папке). Ключи не печатаются и не пишутся в файлы результатов. Файл `.env` не коммитить.

```
SCRAPECREATORS_API_KEY=...
YOUTUBE_API_KEY=...        # необязательно
```

- **ScrapeCreators:** регистрация на scrapecreators.com, ключ в личном кабинете. 100 кредитов при регистрации без карты (проверено 30.11.2026: баланс 100; документация сумму не называет — перед работой запусти `credits`). Баланс — `python scripts/competitors.py credits` (кредиты не тратит).
- **YouTube Data API:** Google Cloud Console (console.cloud.google.com) → создать проект → «APIs & Services» → «Library» → включить «YouTube Data API v3» → «Credentials» → «Create credentials» → «API key» → ограничить ключ API «YouTube Data API v3». Скрипт отправляет ключ в заголовке `x-goog-api-key`.

## Лимиты и цены (проверено 30.11.2026)

| Сервис | Бесплатно | Стоимость |
|---|---|---|
| ScrapeCreators | 100 кредитов, разово | 1 кредит за запрос (в этом тесте все 17 запросов — по 1); платно: пакет $47 за 25 000 кредитов по данным сайта, не проверялось на странице оплаты. Источник: docs.scrapecreators.com |
| YouTube Data API | 10 000 единиц в сутки на все методы, кроме `search.list`; у `search.list` отдельный лимит 100 вызовов в сутки | по документации `search.list` стоит 1 единицу за вызов, `videos.list`, `channels.list`, `playlistItems.list` — по 1. README `kirbah/mcp-youtube` пишет 100 единиц за поиск — устарело или иная схема; ориентируйся на developers.google.com/youtube/v3/determine_quota_cost |
| Apify Free | $5 в месяц, без переноса, без доплаты | от $1,70 до $4 за 1000 результатов в зависимости от актора; apify.com/pricing |

MCP `kirbah/mcp-youtube` (MIT): инструменты `searchVideos`, `getVideoDetails`, `getChannelStatistics`, `getChannelTopVideos`, `getTranscripts` и др. Нужен `YOUTUBE_API_KEY`; транскрипты работают без ключа; `findConsistentOutlierChannels` требует MongoDB. Для скилла не нужен: скрипт делает то же напрямую. Живьём не проверялся.

## Команды

Все команды печатают JSON; `--out файл` пишет в файл. Каждый запрос ScrapeCreators — 1 кредит. `--no-sc` (перед командой) запрещает запросы к ScrapeCreators: YouTube — только через `YOUTUBE_API_KEY`, остальные площадки остановятся с сообщением. Используй, когда пользователь просит не тратить кредиты.

```
python scripts/competitors.py credits
python scripts/competitors.py search-accounts --platform instagram --query "нейросети для контента"
python scripts/competitors.py search-accounts --platform tiktok --query "нейросети контент"
python scripts/competitors.py search-accounts --platform youtube --query "нейросети для контента"
python scripts/competitors.py search-videos --platform tiktok --query "автоматизация контента нейросети"
python scripts/competitors.py search-videos --platform instagram --query "нейросети для рилс"
python scripts/competitors.py account-videos --platform instagram --handle oireels --handle other.account --out accounts.json
python scripts/competitors.py account-videos --platform tiktok --handle neirostroy67 --pages 2 --out accounts.json
python scripts/competitors.py account-videos --platform youtube --handle @name --out accounts.json
python scripts/competitors.py --no-sc search-accounts --platform youtube --query "контент завод" --out search/yt_acc_1.json
python scripts/competitors.py search-videos --platform threads --query "нейросети контент" --out search/th_vid_1.json
python scripts/competitors.py candidates --in search/yt_acc_1.json --in search/th_vid_1.json --out candidates.json --md candidates.md
python scripts/competitors.py table --in accounts.json --only-outliers --out table.md
```

- `--max-age-days N` (свежесть, выбирает пользователь — `brief.md`, решение 55): `search-videos` — только ролики не старше N дней (YouTube — фильтр `publishedAfter` в запросе, остальные площадки — после ответа, ролики без даты остаются); `account-videos` — медиана по всем загруженным роликам, а выбросы отмечаются только среди роликов не старше N дней.
- Порог один для всех (решение 50): выброс — ролик с просмотрами ≥ медиана просмотров аккаунта ×2 (`--factor 2`). Медиана считается по загруженным роликам (одна страница: Instagram ≈ 12, TikTok ≈ 10, YouTube ≈ 48 Shorts); `--pages N` берёт больше (N запросов на аккаунт). Роликов с просмотрами меньше 10 (`--min-videos`) — у аккаунта `too_few`, в таблице «мало данных», выбросы не отмечаются: догрузи `--pages 2` или возьми другой аккаунт. Порог пользователю не меняем.
- Схема работы: `search-accounts` и `search-videos` (по 3–5 запросов на площадку) → `candidates` → отбор по языку и нише → **утверждение списка пользователем** → `account-videos` для утверждённых аккаунтов → `table --only-outliers` → разбор лучших роликов.
- `candidates` запросов не делает (кроме `--yt-followers`: подписчики YouTube-каналов через YouTube Data API, 1 единица квоты на 50 каналов, без кредитов — поиск видео YouTube подписчиков не отдаёт): сводит выдачу поиска в один список аккаунтов без повторов — площадка, имя, подписчики, по каким запросам найден, сколько его роликов в выдаче, лучший ролик в выдаче, ссылка, `fetch_as` (что передать в `account-videos --handle`). Порядок: сначала найденные по нескольким запросам и с несколькими роликами в выдаче.

## Утверждение списка конкурентов

Один раз на проект, до `account-videos` (он тратит кредиты на каждый аккаунт).

1. Из `candidates.md` убери явно чужое: другой язык, другая ниша, магазины, агрегаторы без автора. Добавь конкурентов, которых назвал пользователь (`brief.md`).
2. Покажи пользователю таблицу: №, площадка, аккаунт со ссылкой, подписчики, лучший ролик в выдаче и одна строка «почему подходит» — твоя гипотеза, отдельно от цифр. Отдельно — кого убрал и почему, одной строкой. Предложи, каких 10–20 разобрать.
3. Спроси: кого убрать, кого добавить (ссылки или ники). Без ответа `account-videos` не запускай.
4. Утверждённый список — `<проект>/competitors.json`: `{"status": "approved", "at": "<дата>", "accounts": [...]}` (записи из `candidates.json` и добавленные пользователем). Следующие ролики проекта берут его без повторного вопроса; новых конкурентов добавляй по просьбе пользователя или с его «да».

## Threads

Проверено вживую 08.12.2026 (3 кредита ScrapeCreators; сырые ответы — `bench/results/kp-competitors/2026-12-08/threads/`).

- **Поиск — по одному слову.** `search-accounts`/`search-videos --platform threads` (`/v1/threads/search`): «нейросети» — 19 постов за 1 кредит; запросы из нескольких слов («контент завод нейросети», «AI content automation») — 0 постов. Пустой ответ кредит не тратит. Фильтра по дате нет: в выдаче посты от 2025 года. Аккаунты — авторы найденных постов: поиск пользователей (`/v1/threads/search/users`) ищет по имени, а не по теме.
- **Посты аккаунта** — `account-videos --platform threads` (`/v1/threads/user/posts`): последние ~15 постов за 1 кредит (документация пишет 20–30), `--pages` не действует.
- Скрипт запрашивает полный ответ: с `trim=true` пропадают ролики (`video_versions`) и счётчики ответов и репостов. Полный ответ — ~400 КБ на запрос.
- Просмотров нет: выброс считается по лайкам (медиана лайков аккаунта ×2, от 10 постов). Ответы и репосты — в выдаче скрипта (`replies`, `reposts`). Подписчиков в поиске нет — только в профиле (`/v1/threads/profile`, 1 кредит, в скрипт не включён).
- Посты в основном текст и фото: в выдаче «нейросети» видео у 3 из 19 (одно — в карусели). У видео `has_video: true` и `video_url` — прямая ссылка на файл, временная: скачать сразу `curl -L -o <slug>.mp4 "<video_url>"` (проверено: H.264 1280×720, 113 с). yt-dlp Threads не поддерживает (2026.12.06: «Unsupported URL»).
- Threads по умолчанию не ищи: добавляй, если пользователь ведёт Threads или просит. Для коротких роликов Threads — слабый источник: мало видео, поиск по одному слову даёт шумную выдачу (футбол, психология, мемы рядом с нейросетями).

## Разбор лучших роликов (yt-dlp)

yt-dlp скриптом не ставится. Проверка: `python -m yt_dlp --version`. Установка: `python -m pip install -U "yt-dlp[default,curl-cffi]"` (`curl-cffi` — для сайтов, где нужна подмена браузера). На ПК владельца стоит с 01.12.2026, версия 2026.11.23.

```
python -m yt_dlp --js-runtimes node -S "res:1080,vcodec:h264,ext:mp4:m4a" --merge-output-format mp4 -o "<slug>.%(ext)s" URL
python -m yt_dlp --js-runtimes node --skip-download --write-subs --write-auto-subs --sub-langs "ru,ru-orig" -o "<slug>" URL
ffmpeg -i <slug>.mp4 -vf "fps=1/1.5,scale=-2:540" frames/%03d.jpg
```

- `--js-runtimes node`: YouTube без JS-среды отдаёт не все форматы и пишет предупреждение; по умолчанию yt-dlp ищет только deno, Node 20+ у нас уже есть.
- Субтитры — одним языком за запрос: несколько языков подряд YouTube режет ошибкой 429 (проверено 01.12.2026). Нет русских — повтори с `en,en-orig`. Шаблон `ru.*` не использовать: он тянет автопереводы (`ru-en`) и ловит 429.
- Субтитры оставляй в `.vtt`, без `--convert-subs srt`: в автосубтитрах YouTube есть время каждого слова, `rhythm.py` раскладывает слова по планам без повторов; в `.srt` оно теряется.
- Проверка 01.12.2026 из РФ без VPN и входа: YouTube Shorts — видео 1080×1920 H.264 и русские автосубтитры; Instagram Reels — видео 1080×1920 (VP9, H.264 нет), субтитров нет — текст распознаванием (`scripts/transcribe.py`); TikTok — `Your IP address is blocked from accessing this post`, нужен VPN.
- Если площадка требует вход: `--cookies-from-browser chrome` (или `firefox`, `edge`) — только с согласия пользователя, это его сессия. Нет доступа к видео — так и напиши в `research.md`, содержание не выдумывай. Кадры — `references/qa.md`, «Кадры».

## Формат `research.md`

Таблица выбросов (строки из `table`), затем разбор по каждому ролику.

```
| Аккаунт | Ссылка | Дата | Просмотры | Медиана аккаунта | Кратность |
|---|---|---|---|---|---|
| oireels (instagram) | https://www.instagram.com/reel/... | 2025-07-05 | 449 221 | 1 357 | x331.0 |
```

Под таблицей по каждому ролику: хук дословно, структура по секундам, приёмы, гипотеза «почему сработало» (отдельно от фактов). Нет данных — «нет данных».

## Ограничения

- Бесплатные 100 кредитов ScrapeCreators разовые: ≈ 17 запросов ушло на весь тест сравнения. Полный проход по нише (3–5 запросов поиска на площадку × 3 площадки + `account-videos` для 10–20 аккаунтов) — 30–50 кредитов; YouTube с `YOUTUBE_API_KEY` кредитов не тратит. Перед проходом проверь остаток (`credits`). Не гоняй `--pages` без нужды.
- Выдача по ключевым словам шумная, много мелких и нерелевантных аккаунтов; проверяй язык и нишу.
- Поиск аккаунтов Instagram возвращает около 5 профилей, подписчики не у всех (`null`).
- Поиск YouTube Shorts через ScrapeCreators не возвращает канал и дату (с `YOUTUBE_API_KEY` они есть).
- Медиана по одной странице — грубая оценка; выбросы проверь глазами.
- Режим YouTube Data API проверен 01.12.2026 ключом владельца.
- Просмотры — снимок на момент запроса; у части роликов `null`.
