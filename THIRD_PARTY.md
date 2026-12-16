# Происхождение файлов

В комплект включены полностью каталоги навыков для Blender из двух проектов. Внешние ссылки внутри инструкций ведут к материалам авторов. Надстройка Blender, внешние сервисы, личная конфигурация Codex и учётные данные в комплект не входят.

| Проект | Версия и исходные файлы | В проекте | Лицензия |
|---|---|---|---|
| Scenario Inc. | [skills-v0.64.0, skills/dcc/blender](https://github.com/scenario-labs/skills/tree/ba5474f9524b504f77834029e88bc6eac863325d/skills/dcc/blender) | 15 папок `.agents/skills/scenario-blender-*`, 97 файлов | [MIT](docs/third-party/scenario/LICENSE) |
| EL4CTEO | [v2.1.1, skills](https://github.com/EL4CTEO/blender-skills/tree/164b01d081a3a45920402b527c0dddb4b02a3b14/skills) | 28 папок `.agents/skills/blender-*`, 155 файлов | [MIT](docs/third-party/el4cteo/LICENSE) |

Исходные файлы навыков сохранены без изменений. В [шаблоне манифеста дополнения](.agents/skills/blender-addon-development/assets/addon_template/blender_manifest.toml) автор указал `SPDX:GPL-3.0-or-later` для создаваемого дополнения. При использовании этого шаблона проверьте его параметры.

[skills.lock.json](skills.lock.json) хранит точные версии, имена папок и SHA-256 каждого из 252 файлов. При обновлении сравните файлы с соответствующими исходными версиями, сохраните лицензии и повторите проверку на учебной машине.

В Practico добавлены собственные инструкции, профили субагентов, проверка комплекта, учебные задания и сцена с мячом. [Codex-and-Blender](https://github.com/danielsobrado/Codex-and-Blender) можно изучить как отдельный пример организации проекта. Его код в этот комплект не включён.
