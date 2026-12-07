<p align="center"><img src="docs/media/hero.jpg" width="100%"></p>

<h1 align="center">✻ FACET</h1>
<p align="center"><b>На входе фото. На выходе кинематографичный ролик с трассировкой лучей.</b><br>
Движок для ИИ-агентов: превращает любой продукт в 60-секундный фильм на 60 fps с облётом, макро, профилем,<br>
честной разборкой по слоям и сборкой обратно.</p>

---

## Что это

Вы показываете Claude (или любому агенту) фото продукта или описываете его. Агент пишет один Python-файл,
в котором продукт собран из настоящей геометрии: каждый бриллиант огранён по граням, каждая деталь отдельным объектом.
Дальше всё делает FACET:

- **Физически честная картинка.** Трассировка лучей в Cycles, бриллиант с коэффициентом преломления 2.417 и дисперсией («игрой»),
  сапфировое стекло с просветлением, шлифованный металл, кожа с фактурой крокодила.
- **Встроенный режиссёр.** Пять планов с таймингом до кадра: облёт → макро с малой глубиной резкости → профиль → разборка → сборка.
- **Разборка без читерства.** `facet check` до рендера доказывает, что ни одна деталь не проходит сквозь другую.
- **Работает везде.** Mac (Metal), NVIDIA (OptiX/CUDA), AMD, Intel, обычный процессор. Несколько видеокарт, продолжение после обрыва.
- **Облако одной командой.** `bash cloud/setup.sh && bash cloud/film.sh scene.py`. Наш ролик на 3600 кадров: 56 минут на 2× RTX 4090.
- **Вирусная нарезка.** `facet cut` делает сплит-экран «ролик + терминал агента» в 16:9, 4:3 или 9:16. Все цифры на экране настоящие.

## Быстрый старт

```bash
python3 facet.py doctor                                   # находит Blender, ffmpeg, видеокарту
python3 facet.py check   examples/ring/scene.py           # проверка разборки
python3 facet.py still   examples/ring/scene.py --at macro
python3 facet.py preview examples/ring/scene.py           # быстрый черновой ролик
python3 facet.py render  examples/ring/scene.py           # финал: 60 с, 60 fps, 1080p
python3 facet.py cut     out/ring/ring_60fps.mp4 --layout 4x3
```

Нужны **Blender 4.2+** (бесплатно) и **ffmpeg**. Пошагово для Mac, Windows и Linux: [docs/INSTALL.md](docs/INSTALL.md).
Рендер на арендованном сервере (immers.cloud за рубли, Vast.ai за крипту, RunPod): [docs/CLOUD.md](docs/CLOUD.md).

## Для агентов

- **Claude**: установите скилл из `skill/facet` (или файл `dist/facet.skill`) и напишите «сделай FACET-ролик этих часов».
- **Codex, Cursor, Copilot, Gemini CLI**: просто откройте репозиторий, они читают `AGENTS.md` / `GEMINI.md`.

Как всё устроено внутри: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md). Как написать свою сцену: [docs/SCENE_API.md](docs/SCENE_API.md).
