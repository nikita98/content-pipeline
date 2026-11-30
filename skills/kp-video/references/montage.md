# Монтаж: Remotion, шрифты, звук, безопасные зоны

Проверено на Remotion 4.0.547, ffmpeg 9.1, Node 24, npm 12 (Windows), 30.11.2026.

## Проект Remotion — один на проект пользователя
```
cd <project>
mkdir remotion && cd remotion
npm init -y
npm install remotion @remotion/cli @remotion/captions @remotion/google-fonts react react-dom typescript @types/react
```
- Зависимости ~340 МБ — ставим один раз на проект, не в папку каждого ролика.
- npm 12 по умолчанию не запускает install-скрипты пакетов и пишет предупреждение про esbuild; Remotion работает и без них. Если рендер падает на esbuild — `npm install-scripts approve esbuild`.
- Лицензия Remotion: бесплатно для частных лиц и компаний до 3 человек; больше — платная Company License (https://www.remotion.dev/license). Сказать пользователю, если он компания больше 3 человек.
- Материалы ролика копируй в `remotion/public/<video_id>/` и подключай через `staticFile()`; данные (words, storyboard, segments) — как props композиции.
- Каждый ролик — своя композиция `id = <video_id>` с `width=1080`, `height=1920`, `fps=30`, `durationInFrames = ceil(duration * 30)`.

## Шрифты
- Только с кириллицей. Проверка шрифта Google Fonts: ответ `https://fonts.googleapis.com/css2?family=<Имя>` с браузерным User-Agent содержит блок `/* cyrillic */`.
- Проверено с кириллицей: Oswald, Russo One, Unbounded, Yanone Kaffeesatz, Tektur, Rubik Mono One, Caveat, Marck Script, Bad Script, Neucha, Pacifico, Montserrat, Manrope, Golos Text, Onest, JetBrains Mono, IBM Plex Mono. Без кириллицы: Bebas Neue.
- В Remotion: `import {loadFont} from '@remotion/google-fonts/Oswald'; const {fontFamily} = loadFont('normal', {weights: ['700'], subsets: ['cyrillic', 'latin']});`
- Свои шрифты (файлы) — `@font-face` со `staticFile()`; лицензия — в `assets.json`.

## Слои композиции
1. Фон и моушн-дизайн сцен из `storyboard.json`.
2. Аватар: `<OffthreadVideo src={staticFile('…/v1.webm')} transparent muted />` внутри `<Sequence from={round(start*30)} durationInFrames={round(duration*30)}>`. MP4 без альфы — `muted`, кадрирование маской.
3. Субтитры из `captions.json`: `createTikTokStyleCaptions({captions, combineTokensWithinMilliseconds: 800})` из `@remotion/captions`, активное слово — акцентным цветом. Субтитры — внутри safe zone.
4. Звук: одна дорожка `voice.wav` (`<Audio src=…/>`), музыка и эффекты — отдельные `<Audio>` с громкостью; звук аватара и B-roll — `muted`.

## Отрезки для аватара
`python scripts/heygen.py segments --words audio/words.json --audio audio/voice.wav --ranges 0-3.4,21-24.5,40-end --out avatar`
Границы подтягиваются к середине ближайшей паузы ≥ 0,2 с; резка без изменения скорости (`atrim`). Итог печатается в % экранного времени — ориентир 30%.

## Звук
Стартовые значения: речь −14 LUFS, пики ≤ −1 dBTP; музыка под речью на 18–24 дБ тише, в паузах > 1 с — на 8–10 дБ тише; эффекты на 6–12 дБ тише речи.

Приглушение музыки под голос в Remotion — громкость по кадру из `words.json`:
```ts
const speaking = (t: number) => words.some(w => t >= w.start - 0.15 && t <= w.end + 0.3);
// volume: 0.08 (≈ −22 дБ) под речью, 0.3 (≈ −10 дБ) в паузах > 1 с; сглаживание interpolate за 9–15 кадров
<Audio src={staticFile('music.mp3')} volume={(f) => smoothVolume(f)} />
```
После рендера — нормализация всего ролика в два прохода (видео копируется без перекодирования):
```
ffmpeg -i out/render.mp4 -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null -
ffmpeg -i out/render.mp4 -c:v copy -af loudnorm=I=-14:TP=-1:LRA=11:measured_I=<input_i>:measured_TP=<input_tp>:measured_LRA=<input_lra>:measured_thresh=<input_thresh>:offset=<target_offset>:linear=true -c:a aac -b:a 192k out/final_v1.mp4
```
Музыка и эффекты — только с лицензией (YouTube Audio Library, Pixabay Music, Freesound с атрибуцией по CC, платные библиотеки); источник и лицензия — в `assets.json`. Лицензии каждого трека проверять на странице трека.

## Рендер
```
npx remotion render <video_id> ../videos/<video_id>/out/test_v1.mp4 --frames=0-299     # тест 10 с
npx remotion render <video_id> ../videos/<video_id>/out/render_v1.mp4 --codec=h264 --crf=18
```
Затем нормализация звука (выше) и `scripts/qa.py`.

## Безопасные зоны (1080×1920)
Общая консервативная зона для важного текста: слева 70, справа 180, сверху 250, снизу 670 px — свободная область 830×1000 по центру.
Откуда: официальных цифр в пикселях площадки не публикуют. TikTok в справке по рекламе даёт файлы зон, зависящих от длины подписи (https://ads.tiktok.com/help/article/video-ads-specifications); сторонние замеры по этим файлам — сверху 240, снизу 660, по бокам 120 px. Обзоры для Reels и Shorts дают меньшие отступы (снизу 320–420 px), поэтому зона по TikTok покрывает все три площадки. Сводки: https://www.ignitesocialmedia.com/content-creation/what-are-the-safe-zones-for-tiktoks-and-instagram-reels/ , https://adaptlypost.com/blog/social-media-safe-zones-2026-complete-guide . Перед публикацией посмотреть ролик в приложении на телефоне.
Лицо аватара и крупный текст держи в центральной зоне; в красные зоны — только фон и декор.

## ffmpeg 9
- Опция `-filter_complex_script` удалена; фильтр из файла: `-/filter_complex file.txt`.
- На Windows у ffmpeg часто нет fontconfig: для `drawtext` указывать `fontfile='C\:/Windows/Fonts/arial.ttf'`.
