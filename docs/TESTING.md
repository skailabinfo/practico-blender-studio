# Техническая проверка

Все команды выполняйте из папки с `AGENTS.md`. На Windows заменяйте `python3` на `py -3`. Отдельные пакеты pip для этих команд не нужны.

## Комплект и первый кадр

```bash
python3 scripts/doctor.py
python3 scripts/doctor.py --demo
```

Вторая команда создаёт новую версию в `outputs/first-run/`. В ней должны быть `preview.png` размером 352 × 440, `shot.blend` на кадре 25 и `blender.log`. При повторной проверке предыдущая версия сохраняется. Настройка MCP и проверка связи с открытой сценой выполняются отдельно по [основной инструкции](../README.md).

## Сборка анимации и проверка модели

```bash
python3 .agents/skills/blender-core/scripts/run_in_blender.py --list
python3 .agents/skills/blender-core/scripts/run_in_blender.py --blend examples/tennis/examples/shot.blend --tool env_report -- --limit 20
python3 examples/tennis/run.py check --scenario
python3 examples/tennis/run.py stills --scenario
python3 examples/tennis/run.py preview --scenario
python3 examples/tennis/tests/test_pipeline.py -v
```

Первая команда покажет каталог из 45 инструментов EL4CTEO. Вторая прочитает сохранённую сцену. Для обеих используйте `BLENDER_EXE`, если Blender не находится автоматически. В инструкциях EL4CTEO путь `skills/` соответствует локальному каталогу `.agents/skills/`.

Сценарий `examples/tennis/run.py` собирает учебный пример из [параметров](../examples/tennis/shots/SH010.json) и сохраняет каждый запуск в своей подпапке `examples/tennis/out/SH010/`. Для отдельных изображений с контактным листом нужен FFmpeg, для MP4 и тестов также нужен ffprobe. Можно указать пути через `FFMPEG_BIN` и `FFPROBE_BIN`.

| Команда | Что проверять |
|---|---|
| `check --scenario` | Откройте `result.json`. Поле `passed` должно быть истинным. `scenario_motion` содержит разбор движения из подключённого сценария анимации. |
| `stills --scenario` | В `review.jpg` пять кадров. Мяч остаётся в кадре и касается корта в середине. |
| `preview --scenario` | В `clip.mp4` 48 кадров, 24 кадра/с, 2 секунды. Сравните кадры 24–26 и переход с последнего на первый. |
| `tests/test_pipeline.py -v` | Четыре теста проверяют повторяемость, выход за границу кадра, некорректную частоту кадров и кодирование короткого видео. |

Флаг `--scenario` запускает локальный модуль анимации. Доступ к живой сцене через MCP он не проверяет. В отчёте поле `visual_review` остаётся `pending`, пока отдельный наблюдатель не оценит изображение и движение.

Перед занятием на целевой машине проверьте реальный запуск трёх профилей в локальном Codex, выполните тест подключения Scenario к открытой сцене и сверяйте версию Blender. Список доступных инструментов сам по себе не проверяет их работу.
