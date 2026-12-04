# Скиллы kp-*

Порядок разработки и правила — `AGENTS.md`, разделы «Скиллы» и «Разработка скилла».

| Скилл | Что делает | Статус |
|---|---|---|
| `kp-bench` | стенд этапа 3: тесты распознавания, озвучки, очистки звука, монтажа; запись и свод результатов | готов, идут тесты |

Шаги конвейера (`kp-orchestrator` … `kp-funnel`, список — `site/data/steps.json`) пока не написаны.

Структура скилла:
```
skills/kp-<шаг>/
  SKILL.md
  scripts/      CLI-скрипты (Python 3.10+ или Node 20+)
  references/   справочные файлы, которые скилл читает по необходимости
  assets/       шаблоны и входные файлы
  evals/        тестовые запросы на русском: <случай>/case.yaml, prompt.md, graders/
```

Правим только здесь. Копии для агентов: `python tools/install_skills.py [имя]` → `.claude/skills/` и `.agents/skills/` (не в git, `evals/` не копируется).

## Установка на пустой компьютер (для пользователя)

Публичный репозиторий https://github.com/nikita98/kp-skills — скрипты установки и kp-video без `evals/`. Одна команда ставит недостающие Node.js 20+, Python 3.10+, ffmpeg (Windows — winget, macOS — Homebrew), общее окружение `~/.kp-video/` (распознавание речи, yt-dlp, mediapipe, Remotion), кладёт скилл всем найденным агентам (`~/.claude/skills/`, `~/.agents/skills/`) и открывает страницу «Подключение сервисов» для ключей (`connect.py`); агента нет — пишет, какой поставить.
- Windows (PowerShell): `irm https://raw.githubusercontent.com/nikita98/kp-skills/main/install.ps1 | iex`
- macOS (Терминал): `curl -fsSL https://raw.githubusercontent.com/nikita98/kp-skills/main/install.sh | bash`

Обновить публичный репозиторий после правок скилла: `python tools/publish_skills.py --out <клон kp-skills>`, затем коммит и пуш там. Исходники скриптов — `tools/public/` (правим здесь, не в kp-skills).

Проверено 04.12.2026 в Linux: `install.sh` по публичной ссылке (с агентом и без, повторная установка, не хватает программы), `npx skills add nikita98/kp-skills@kp-video`. Не проверено: `install.ps1` (запуск PowerShell в облачной среде заблокирован), установка программ через winget и Homebrew на настоящих Windows и Mac.

## Установка одной командой из рабочего репозитория (для тестировщика, нужны Node.js и Git с доступом)

Одна команда для Windows и macOS, ставит скилл всем ИИ-агентам, которые есть на компьютере:
```
npx skills add "nikita98/content-pipeline#<ветка>@kp-video" -g -y --copy
```

- Запускать в обычном терминале (Windows — PowerShell или «Командная строка», macOS — «Терминал»), из любой папки.
- `#<ветка>` — ветка или тег; без него — ветка по умолчанию. Ветку с `/` в имени можно писать только так: ссылка `.../tree/<ветка>/...` ветку с `/` не понимает. `@kp-video` — какой скилл ставить.
- Агента не указываем (`-a` нет): установщик сам находит агентов на компьютере и ставит каждому. Claude Code — в `~/.claude/skills/kp-video` (Windows: `%USERPROFILE%\.claude\skills\kp-video`); Codex, OpenCode, Kimi Code, Gemini CLI, Cursor, GitHub Copilot и другие — в общую папку `~/.agents/skills/kp-video`, которую они читают. Запущенная из самого агента, команда ставит только ему и в общую папку.
- `-g` — в личные скиллы, работает в любом проекте; `-y` — без вопросов; `--copy` — копия вместо ссылки (на Windows ссылки требуют прав администратора или режима разработчика). Повтор команды ставит свежую версию.
- Только одному агенту — добавить `-a claude-code` (или `-a codex`, `-a opencode`, `-a kimi-code-cli`); всем 79 поддерживаемым, даже не найденным, — `-a '*'`.
- Нужны Node.js 22.20+ и Git с доступом к репозиторию (он приватный).
- PowerShell пишет «выполнение сценариев отключено» — та же команда с `npx.cmd` вместо `npx`.
- Установщик разбирает заголовок `SKILL.md` строгим YAML: значение с `: ` внутри — только в кавычках, иначе скилл не найдётся. `description` — до 1024 символов.
- Проверено 04.12.2026 (`skills` 1.10.1, Linux, чистая домашняя папка): без `-a` найдены 5 агентов из 79 (Claude Code, Codex, Gemini CLI, Kimi Code CLI, OpenCode), скилл скопирован в `~/.claude/skills/` и `~/.agents/skills/`. На Windows и macOS — проверить.
