# Тесты kp-video

Кейсы срабатывания и поведения (skill-creator): прогон со скиллом и без, сравнение.
- `rils-start` — общий запрос «сделай рилс»: исследование, референсы, никаких трат до выбора идеи.
- `short-from-topic` — тема задана: хуки, сценарий, остановки A и B, без CTA.
- `voice-before-avatar` — озвучка только по утверждённому сценарию, аватар — после утверждения звучания; сумм не спрашивает.
- `resume-progress` — продолжение по `progress.json` без повторных вопросов.
- `preferences-memory` — правила из `preferences.md` применяются в новом сценарии.
- `fast-ready-script` — быстрый режим: готовый сценарий пользователя без исследования и идей, текст дословно, разметка, точка B. Перед прогоном — `projects/demo/brief.md` и `projects/demo/brand.json`.

Для `resume-progress` и `voice-before-avatar` перед прогоном создать папку `projects/demo/videos/2026-12-01_test/` с `progress.json` (A и B утверждены, stage = voice) и `script/script_v1.json` (образец — `references/formats.md`). Для `preferences-memory` — `projects/demo/brief.md` и `projects/demo/preferences.md` с правилами «хук не длиннее 6 слов» и «не использовать слово „лайфхак“».

Боевой прогон — один ролик от идеи до MP4 на реальном аккаунте HeyGen владельца.
Журнал: что пошло не так, исправил ли агент сам, сколько попыток, что поправить в скилле.
