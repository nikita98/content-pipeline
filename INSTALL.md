# Установка скиллов для роликов — инструкция для ИИ-агента

Пользователь прислал ссылку на этот файл и попросил установить, обновить или удалить скиллы. Выполни это сам. Пользователь может ни разу не открывать консоль и не знать английского.

## Как говорить с пользователем
- Только по-русски, простыми словами, без терминов: не «npx», «PATH», «symlink», а «программа для установки», «папка со скиллами».
- Не проси открывать консоль, PowerShell или Терминал и вводить команды — все команды выполняешь ты.
- Перед каждой установкой программы на компьютер скажи, что ставишь и зачем, одной строкой, и дождись «да».
- Если агент спрашивает разрешение на команду, предупреди заранее: «Сейчас появится запрос на разрешение — нажмите „Разрешить“».
- В конце — коротко, что сделано и что делать дальше. Без списка команд.

## Что ставим
Скиллы из репозитория `nikita98/content-pipeline`: `kp` (меню), `kp-competitors` (конкуренты), `kp-video` (идеи, сценарий, озвучка, аватар), `kp-edit` (монтаж). Служебный `kp-bench` не ставится.

Версия: по умолчанию последняя из ветки `main`. Если пользователь назвал коммит — ставь его: в командах ниже `<источник>` = `nikita98/content-pipeline@<коммит>`, в адресе архива `<ref>` = `<коммит>`; без коммита `<источник>` = `nikita98/content-pipeline`, `<ref>` = `refs/heads/main`.

## Установка

### 1. Проверь, что есть
- Система: Windows или macOS.
- `node --version` — нужна 22.20 или новее.

### 2. Основной способ — программа установки skills (нужен Node 22.20+)
```
npx -y skills@1.10.0 add <источник> -g -a claude-code -a codex -y
```
Ставит в `~/.agents/skills/` (Codex, Kimi Code, OpenCode и другие) и ссылками в `~/.claude/skills/` (Claude Code), без вопросов.

Нет Node или версия старше — предложи поставить (Node всё равно нужен для монтажа): Windows — `winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements`; macOS — `brew install node`, если есть Homebrew, иначе скачай установщик с https://nodejs.org/en/download и открой его (`open <файл.pkg>`), пользователь нажмёт «Продолжить». После установки Node команда `node` может не находиться до перезапуска агента — тогда используй способ 3, не заставляй перезапускать.

### 3. Запасной способ — без Node: архив с GitHub
Windows (PowerShell):
```
$ref = "<ref>"
$tmp = Join-Path $env:TEMP "kp-skills"; Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory $tmp | Out-Null
Invoke-WebRequest "https://codeload.github.com/nikita98/content-pipeline/zip/$ref" -OutFile "$tmp\repo.zip"
Expand-Archive "$tmp\repo.zip" $tmp
$src = Get-ChildItem $tmp -Directory | Where-Object Name -like "content-pipeline-*" | Select-Object -First 1
foreach ($dst in "$HOME\.agents\skills", "$HOME\.claude\skills") {
  New-Item -ItemType Directory $dst -Force | Out-Null
  foreach ($s in "kp", "kp-competitors", "kp-edit", "kp-video") {
    Remove-Item "$dst\$s" -Recurse -Force -ErrorAction SilentlyContinue
    Copy-Item "$($src.FullName)\skills\$s" "$dst\$s" -Recurse
    Remove-Item "$dst\$s\evals" -Recurse -Force -ErrorAction SilentlyContinue
  }
}
Remove-Item $tmp -Recurse -Force
```
macOS:
```
ref="<ref>"; tmp="$(mktemp -d)"
curl -fsSL "https://codeload.github.com/nikita98/content-pipeline/zip/$ref" -o "$tmp/repo.zip" && unzip -q "$tmp/repo.zip" -d "$tmp"
src="$(ls -d "${tmp:?}"/content-pipeline-*)"
for dst in "$HOME/.agents/skills" "$HOME/.claude/skills"; do
  mkdir -p "$dst"
  for s in kp kp-competitors kp-edit kp-video; do rm -rf "${dst:?}/${s:?}"; cp -R "${src:?}/skills/$s" "$dst/$s"; rm -rf "${dst:?}/${s:?}/evals"; done
done
rm -rf "${tmp:?}"
```
Переменные в путях удаления — только в форме `${имя:?}`: пустая переменная остановит команду, а не удалит лишнее.

### 4. Проверь
В `~/.claude/skills/` и `~/.agents/skills/` есть папки `kp`, `kp-competitors`, `kp-edit`, `kp-video`, в каждой — `SKILL.md`.

### 5. Программы для работы скиллов
Предложи поставить сразу, одним «да», чтобы потом не отвлекаться (что уже есть — пропусти):
- Python 3.10+ — скрипты скиллов. Windows: `winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements`; macOS: `brew install python`.
- ffmpeg — звук и видео. Windows: `winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements`; macOS: `brew install ffmpeg`.
- Node 22.20+ — монтаж (если не поставил на шаге 2).

Нет `winget` (старая Windows) или Homebrew (macOS) — дай ссылки и скажи по-русски, какую кнопку нажать: Python — https://www.python.org/downloads/ (на Windows отметить галочку «Add python.exe to PATH»), ffmpeg — https://www.gyan.dev/ffmpeg/builds/, Node — https://nodejs.org/en/download. Пользователь может отказаться: скиллы сами скажут, чего не хватает, когда понадобится.

Ключи сервисов (HeyGen, ScrapeCreators и др.) сейчас не проси: каждый скилл попросит свой ключ, когда он понадобится, и объяснит, где его взять.

### 6. Скажи пользователю
Примерно так: «Готово, скиллы для роликов установлены. Чтобы они заработали, начните новый разговор с агентом (кнопка нового чата или новой сессии) и напишите: „Что ты умеешь?“ — я покажу, с чего начать». Скиллы подхватываются только в новом разговоре.

## Обновление
То же, что установка: способ 2 (`skills` заменит старые версии) или способ 3 (папки перезаписываются). Затем — новый разговор.

## Удаление
- Если ставили способом 2: `npx -y skills@1.10.0 remove kp kp-competitors kp-edit kp-video -g -y` — удаляет и папки в `~/.agents/skills/`, и ссылки в `~/.claude/skills/`.
- Иначе (или если папки остались): удали папки `kp`, `kp-competitors`, `kp-edit`, `kp-video` из `~/.claude/skills/` и `~/.agents/skills/` — только эти четыре, по точному пути, без переменных, которые могут оказаться пустыми.
- Папки проектов пользователя (ролики, сценарии, `brief.md`) не трогай.
- Скажи пользователю: «Скиллы удалены. В новом разговоре их уже не будет».
