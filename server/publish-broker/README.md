# Сервер публикации kp-video (publish-broker)

Решение 79. Небольшой сервер, на котором лежат секреты общих приложений владельца в Google, TikTok и Meta. С ним пользователь не создаёт свои приложения: он только входит в аккаунт, остальное делает `skills/kp-video/scripts/publish.py`. Telegram сервер не нужен: там пользователь сам создаёт бота за 3 минуты.

## Что сервер делает и чего не делает
- Ведёт вход: браузер пользователя → площадка → сервер → `http://127.0.0.1:<порт>/callback/` на компьютере пользователя. Код входа сервер меняет на токены, только если `publish.py` предъявит одноразовый `verifier`, который не покидал компьютер (как PKCE; подпись состояния — HMAC ключом `STATE_KEY`, срок — 15 мин).
- Обновляет токены YouTube и TikTok (для этого нужен секрет приложения). Токен Instagram продлевается без сервера.
- По желанию — временно хранит видео для Instagram: его API берёт Reels только по публичной ссылке. Видео живёт не больше `MEDIA_TTL_MIN` (60 мин) и удаляется сразу после публикации. Место выдаётся только с рабочим токеном Instagram.
- Не хранит токены, аккаунты и журналы пользователей. Состояния нет: перезапуск ничего не теряет.
- Страницы `/privacy` и `/terms` — их требуют проверки приложений Google, Meta и TikTok. Текст в `pages.js` — черновик: проверить юристом, заполнить `OWNER_NAME` и `CONTACT_EMAIL`.

| Путь | Что |
|---|---|
| `GET /` | какие площадки настроены и есть ли хранилище видео |
| `GET /oauth/<google\|tiktok\|instagram>/start?port&c&s` | переход на вход площадки |
| `GET /oauth/<…>/callback` | возврат с площадки на компьютер пользователя |
| `POST /token/<…>` | `{code, state, verifier}` → токены |
| `POST /refresh/<google\|tiktok>` | `{refresh_token}` → новый токен доступа |
| `POST /media`, `PUT/GET/DELETE /media/<id>` | временное видео для Instagram |
| `GET /privacy`, `GET /terms` | страницы для проверок |

Файлы: `broker.js` — весь сервер (стандартный `fetch`-обработчик), `pages.js` — страницы, `node.mjs` — запуск на Node 20+, `wrangler.toml.example` — запуск на Cloudflare Workers.

## Переменные
| Имя | Что | Секрет |
|---|---|---|
| `BROKER_URL` | адрес сервера, `https://…` без `/` в конце | нет |
| `STATE_KEY` | случайная строка ≥ 32 символов (`python -c "import secrets;print(secrets.token_urlsafe(48))"`) | да |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | клиент OAuth Google, тип «Web application» | секрет — да |
| `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET` | приложение TikTok for Developers, платформа Web | секрет — да |
| `INSTAGRAM_APP_ID`, `INSTAGRAM_APP_SECRET` | Instagram App ID и секрет из «API setup with Instagram login» (не Facebook App ID) | секрет — да |
| `OWNER_NAME`, `CONTACT_EMAIL` | для страниц `/privacy` и `/terms` | нет |
| `MEDIA_MAX_MB`, `MEDIA_TTL_MIN` | лимит видео (95) и срок хранения (60) | нет |
| `MEDIA` | хранилище: на Cloudflare — привязка R2, на Node — `--media-dir <папка>` | — |
| `PROVIDER_BASE` | только для тестов: все запросы к площадкам — на подставной сервер | — |

Площадка без пары ID + секрет просто не включается.

## Где разместить — решает владелец
| Вариант | Плюсы | Минусы | Цена |
|---|---|---|---|
| Cloudflare Workers + R2 (`wrangler.toml.example`) | не нужно обслуживать сервер; HTTPS и адрес `*.workers.dev` сразу; запущен локально в `wrangler dev` с R2 — работает | тело запроса до 100 МБ (видео для Instagram — до 95 МБ); доступность `workers.dev` из России без VPN — проверить | бесплатный тариф Workers и R2 — проверить лимиты на https://developers.cloudflare.com/workers/platform/pricing/ и https://developers.cloudflare.com/r2/pricing/ |
| Свой VPS: `node node.mjs` за Caddy или nginx (HTTPS) | любой размер видео; можно хостинг в России | обслуживать сервер, обновления, домен и сертификат | VPS и домен — проверить у выбранного хостинга |

Площадки ходят на сервер только при входе (через браузер пользователя) и когда Instagram забирает видео. Компьютер пользователя — при входе, раз в 1–2 ч для обновления токена TikTok и YouTube и при загрузке видео.

## Что сделать владельцу
1. Разместить сервер (таблица выше), получить адрес `BROKER_URL`, задать переменные. Проверка: `curl <BROKER_URL>/` — в `platforms` нужные площадки.
2. Создать приложения:
   - **Google:** проект Google Cloud, YouTube Data API v3, экран согласия (External, In production, ссылки на `/privacy` и `/terms`), клиент «Web application» с redirect URI `<BROKER_URL>/oauth/google/callback`.
   - **TikTok:** приложение для организации, платформа Web, Login Kit и Content Posting API, разрешения `user.info.basic`, `video.upload`, `video.publish`, redirect URI `<BROKER_URL>/oauth/tiktok/callback`, ссылки на `/privacy` и `/terms`.
   - **Meta:** приложение с Instagram API (вход через Instagram), redirect URI `<BROKER_URL>/oauth/instagram/callback`, Privacy Policy URL, разрешения `instagram_business_basic`, `instagram_business_content_publish` (в одном месте документации — `instagram_business_content_publishing`, сверить в кабинете).
3. Пройти проверки — без них приложением пользуются только сам владелец и добавленные тестировщики:
   - **Google:** проверка приложения для «чувствительной» области `youtube.upload` (видео-демонстрация, ссылки, домен) и аудит YouTube API — без него загрузки из непроверенного проекта могут остаться приватными. https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits — порядок и сроки проверить.
   - **TikTok:** аудит Content Posting API — после него прямые публикации могут быть публичными; до аудита публикации приватные (черновики — проверить). https://developers.tiktok.com/doc/content-sharing-guidelines
   - **Meta:** App Review на Advanced Access для обоих разрешений (скринкаст входа и публикации) и Business Verification — без них публиковать могут только аккаунты, добавленные в приложение. https://developers.facebook.com/docs/instagram-platform/app-review
4. Вписать адрес в скилл: `DEFAULT_BROKER` в `skills/kp-video/scripts/publish.py`, затем `python tools/publish_skills.py`. До этого можно проверять с переменной `KP_PUBLISH_BROKER=<BROKER_URL>`.

Пока проверки не пройдены, приложение работает для аккаунтов, добавленных в него как тестировщики: так можно проверить весь путь на своих аккаунтах.

## Проверка
- Локально с подставными площадками: `node node.mjs --media-dir ./media` с `PROVIDER_BASE=<подставной сервер>`. Тест 06.12.2026: вход в YouTube, TikTok и Instagram через сервер, обмен кода (неверный `verifier` и чужое состояние отклоняются), обновление токенов, видео для Instagram (загрузка, отдача, удаление после публикации; без рабочего токена и с чужой подписью — отказ), публикация на 3 площадки из `publish.py`.
- Тот же код в `wrangler dev` (workerd, локальный R2): вход, обмен, обновление, видео — работает.
- На живых площадках не проверено: нужны приложения владельца.
