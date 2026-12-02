# Скиллы kp-*

Порядок разработки и правила — `AGENTS.md`, разделы «Скиллы» и «Разработка скилла».

| Скилл | Что делает | Статус |
|---|---|---|
| `kp` | меню шагов: что умею, состояние проекта, следующий шаг | черновик |
| `kp-competitors` | шаг 1: поиск конкурентов, ролики-выбросы, разбор лучших — `research.md` | черновик, скрипт проверен на ScrapeCreators |
| `kp-video` | шаги 7, 9: идеи, визуальная система, сценарий, озвучка клоном голоса, аватар HeyGen (точки A–C) | в доработке |
| `kp-edit` | шаги 8, 11, 12: раскадровка, моушн-дизайн, монтаж Remotion, проверка, обложка (точки D–E) | в доработке |
| `kp-bench` | стенд этапа 3 (служебный, `metadata.internal: true`) | готов, идут тесты |

Шаги связаны файлами папки проекта (`_shared/references/formats.md`); переход между шагами — `_shared/references/project.md`. Остальные шаги конвейера (`site/data/steps.json`) пока не написаны.

## Общие файлы
`_shared/` — не скилл (нет SKILL.md, установщик его не видит). Здесь исходники файлов, нужных нескольким скиллам: `references/project.md`, `formats.md`, `setup.md`, `scripts/setup_page.py`, `assets/setup-page/`. Скилл ставится отдельной папкой, поэтому в каждом лежит копия: после правки — `python tools/sync_shared.py`, проверка — `--check`. Какие файлы в какие скиллы — словарь `TARGETS` в скрипте.

## Установка
Пользователю: `npx skills add nikita98/content-pipeline -g` (Node 22.20+; `--skill <имя>` — один шаг; `npx skills update` — обновить). Разработчику: `python tools/install_skills.py [имя] [--global]`.

Структура скилла:
```
skills/kp-<шаг>/
  SKILL.md
  scripts/      CLI-скрипты (Python 3.10+ или Node 20+)
  references/   справочные файлы, которые скилл читает по необходимости
  assets/       шаблоны и входные файлы
  evals/        тестовые запросы на русском: <случай>/case.yaml, prompt.md, graders/
```

Правим только здесь. Копии для агентов: `python tools/install_skills.py [имя]` → `.claude/skills/` и `.agents/skills/` (не в git, `evals/` не копируется). `npx skills` копирует папку скилла целиком, вместе с `evals/`.
