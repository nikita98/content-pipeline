// Pages the platforms' app reviews ask for (Google OAuth verification, Meta App Review, TikTok audit).
// A DRAFT: the owner fills OWNER_NAME, CONTACT_EMAIL (environment variables) and has the text checked by a lawyer.
const style = `<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font:17px/1.55 system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 20px;color:#1d1b19}h1{font-size:28px}h2{font-size:20px;margin-top:28px}</style>`;

export const PRIVACY = `<!doctype html><html lang="ru"><head>${style}<title>Политика конфиденциальности — kp-video</title></head><body>
<h1>Политика конфиденциальности kp-video</h1>
<p>kp-video — инструмент для ИИ-агента на компьютере пользователя: готовит короткие видео и по команде пользователя публикует их в его аккаунты Telegram, YouTube, Instagram и TikTok. Оператор сервиса публикации: {{OWNER_NAME}}, связь: {{CONTACT_EMAIL}}.</p>
<h2>Какие данные обрабатываются</h2>
<ul>
<li><b>Вход в аккаунт (OAuth).</b> Когда пользователь подключает YouTube, Instagram или TikTok, площадка выдаёт код входа. Сервер {{BROKER_URL}} обменивает его на токены доступа и сразу передаёт их на компьютер пользователя. Токены хранятся только на компьютере пользователя; сервер их не сохраняет.</li>
<li><b>Видео для Instagram.</b> Instagram принимает ролик только по ссылке, поэтому видео временно загружается на сервер и удаляется после публикации, но не позже чем через час.</li>
<li><b>Что публикуется.</b> Видео, подпись, название и описание, которые пользователь утвердил. Публикация идёт только после его подтверждения.</li>
</ul>
<h2>Чего мы не делаем</h2>
<ul>
<li>Не храним токены, пароли, видео (кроме временного хранения выше) и сведения из аккаунтов.</li>
<li>Не передаём данные третьим лицам и не используем их для рекламы.</li>
<li>Не читаем личные сообщения, подписчиков и статистику аккаунтов.</li>
</ul>
<h2>Какие разрешения запрашиваются</h2>
<ul>
<li>YouTube: загрузка видео на канал пользователя и чтение названия канала.</li>
<li>Instagram: основные сведения профессионального аккаунта и публикация контента.</li>
<li>TikTok: основные сведения профиля, загрузка видео в черновики и публикация.</li>
</ul>
<h2>Как отозвать доступ и удалить данные</h2>
<p>Отозвать доступ можно в настройках аккаунта: Google — https://myaccount.google.com/permissions, Instagram — «Настройки» → «Приложения и сайты», TikTok — «Настройки» → «Безопасность» → «Приложения и сервисы». На компьютере токены удаляются вместе с файлом <code>~/.kp-video/publish.json</code>. На сервере данных пользователя нет; по любым вопросам — {{CONTACT_EMAIL}}.</p>
<p>Использование данных Google соответствует Google API Services User Data Policy, включая требования Limited Use.</p>
</body></html>`;

export const TERMS = `<!doctype html><html lang="ru"><head>${style}<title>Условия использования — kp-video</title></head><body>
<h1>Условия использования kp-video</h1>
<p>Оператор: {{OWNER_NAME}}, связь: {{CONTACT_EMAIL}}.</p>
<ul>
<li>kp-video публикует видео в аккаунты пользователя только по его команде и после его подтверждения.</li>
<li>Пользователь отвечает за содержание публикаций и права на использованные материалы и соблюдает правила площадок (YouTube, Instagram, TikTok, Telegram).</li>
<li>Сервис публикации предоставляется «как есть»; площадки могут менять свои правила и ограничения.</li>
<li>Пользователь может в любой момент отозвать доступ в настройках своего аккаунта (см. политику конфиденциальности: {{BROKER_URL}}/privacy).</li>
</ul>
</body></html>`;
