# TESSERA 0.1.0 — первая публичная библиотека

[**Русский — оригинал**](RELEASE_NOTES_0_1_0.md) | [English — перевод](RELEASE_NOTES_0_1_0.en.md)

TESSERA объединяет независимые переносимые Agent Skills для ручной работы с AI-агентами. Четыре навыка: управление микроверсиями и проверка Git-тегов; доказательный аудит; планирование Git/GitHub/CI; read-only инвентаризация и REVIEW-план очистки. Python standard library, Git, MIT. Без обязательного облачного сервиса или платного API.

| Навык | Версия |
| --- | --- |
| microversion-release | 0.0.12 |
| project-audit | 0.0.8 |
| repository-workflow | 0.0.6 |
| project-cleanup | 0.0.5 |

## Установка

Скачать именно аттестованный TESSERA-catalog-v0.1.0.zip из [GitHub Releases](https://github.com/TalonSQU/TESSERA/releases) только после подтверждения публикации 0.1.0, сверить SHA-256, manifest и attestation по [Trusted Build](TRUSTED_BUILD.md) и [Immutable Release](IMMUTABLE_RELEASE.md). Распаковать в новый пустой каталог; копировать целую папку навыка в поддерживаемый project-local каталог, явно вызвать навык и независимо проверить результат. Не перезаписывать существующие навыки. GitHub CLI даже с --dir пишет пользовательский lockfile: только отдельная тестовая учётная запись/ВМ. [Установка](../UPDATE.md), [каталог](../CATALOG.json).

## Доказательства и ограничения

База навыков v0.0.133: 5e416257c1ae477da1ea6e0b701ad577b4b4fd17; CI 48159272514 attempt 2 SUCCESS, четыре точных pin; Linux 1276 PASS/3 SKIP, Windows 1267 PASS/12 SKIP. Точные деревья неизменны в 0.1.0. Реальный Codex P01–P04 наблюдался на предыдущем 0.0.132; не заявляется приёмка всех клиентов. Не является sandbox, универсальной системой автоматической активации или обязательного исполнения. Guarded Run/Stop, production update/rollback, профильная изоляция и реальное удаление отложены. Не обходить fail-closed. Raw security policy FAIL, известные остаточные риски описаны в [аудите](RELEASE_AUDIT.md). Не считать наличие файла VERSION публикацией: exact tag/main CI/attestation/immutable release проверяются отдельно.
