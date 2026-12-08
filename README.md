# TESSERA

[**Русский — оригинал**](README.md) | [English — перевод](README.en.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Sashido01/Sashido01/5a14d0c06cb521ee8b1f6b3025f6df5028301068/assets/projects/tessera-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Sashido01/Sashido01/5a14d0c06cb521ee8b1f6b3025f6df5028301068/assets/projects/tessera-light.svg">
  <img src="https://raw.githubusercontent.com/Sashido01/Sashido01/5a14d0c06cb521ee8b1f6b3025f6df5028301068/assets/projects/tessera-dark.svg" alt="TESSERA — Agent Skills / Git / CI" width="100%">
</picture>

**Библиотека независимых навыков для AI-агентов.** Версионируйте проекты, проверяйте факты, планируйте работу и контролируйте рост репозитория. Переносимый формат [Agent Skills](https://agentskills.io/), Python standard library, Git; без обязательных платных API и сервиса-оркестратора.

[Установка](UPDATE.md) · [Каталог](CATALOG.json) · [Архитектура](docs/ARCHITECTURE.md) · [Границы поддержки](docs/RELEASE_0_1_0.md) · [Безопасность](SECURITY.md)

**Статус:** подготовка первого публичного релиза 0.1.0. Текущая версия исходников — [VERSION](VERSION). Подтверждённый baseline v0.0.132: main CI 48112741493, 6/6 PASS. 0.1.0 не считать опубликованным до проверки GitHub Release и аттестованного ZIP.

## 01 / Каталог навыков

| Навык | Назначение | Проверенный pin и поддержка |
| --- | --- | --- |
| [Microversion Release](skills/microversion-release/README.md) | Микроверсии, обязательные аннотированные Git-теги релизов, переносимость между агентами | 0.0.11 — проверенный pin; ручная микроверсионность и проверка тегов |
| [Project Audit](skills/project-audit/README.md) | Доказательный аудит, инвентаризация метаданных и Git | 0.0.7 — проверенный pin; доказательный аудит без автоматических исправлений |
| [Repository Workflow](skills/repository-workflow/README.md) | Локальный Git и GitHub, независимые задачи, CI, интеграция и технический долг | 0.0.5 — проверенный pin; рекомендательное планирование и Git-процесс |
| [Project Cleanup](skills/project-cleanup/README.md) | Инвентаризация, безопасная очистка локального проекта и GitHub, контроль роста | 0.0.4 — проверенный pin; read-only инвентаризация и REVIEW-план |

Таблица фиксирует проверенный снимок v0.0.132; [точные pin](docs/AGENT_PILOT.md). Версии в незавершённой ветке не являются опубликованными pin.

## 02 / Быстрый старт

1. Выберите навыки в [CATALOG.json](CATALOG.json) точного проверенного тега; не используйте плавающий main.
2. Прочитайте README и SKILL.md выбранного навыка; разместите **всю папку** в новом пустом каталоге навыков проекта. [Установка и обновление](UPDATE.md). Не перезаписывайте существующие навыки.
3. Откройте свежий сеанс совместимого агента и явно попросите применить навык. Проверяйте область проекта и результат независимо. В Codex CLI на 0.0.132 наблюдались обнаружение четырёх навыков и P01–P04; полная автоактивация не подтверждена.
4. Для Git-операций и записи файлов требуются доверенная среда и отдельное разрешение владельца; при неизвестном Git-контексте остановитесь.

Пример самостоятельного калькулятора, без записи:

```bash
python skills/microversion-release/scripts/next_version.py 0.0.99 --mode work
python skills/microversion-release/scripts/next_version.py 0.0.100 --mode release
```

Ответы: `0.0.100` и `0.1.0`. Расчёт номера не подтверждает выпуск.

## 03 / Границы первого релиза

0.1.0 — каталог переносимых инструкций и проверяемых локальных помощников для доверенных проектов, с ручным контролем. НЕ система обязательного исполнения, sandbox, автоматический менеджер обновлений или универсальный агент. Guarded Run, Stop hooks, автоактивация, изоляция профиля, production update/rollback и реальная очистка остаются экспериментальными; не включайте их в рабочем профиле. Claude Code/Hermes/Harness не объявляются полностью принятыми. [Матрица испытаний](docs/AGENT_PILOT.md) · [Критерии выпуска](docs/RELEASE_0_1_0.md).

## 04 / Доказательства и проверка

Linux/Python 3.13 и Windows/Python 3.14 — проверенные CI-среды; это не сертификация всех ОС и клиентов. Для разработчиков из доверенного checkout:

```bash
python tools/validate_skills.py
python tools/check_public_paths.py
python tools/check_translations.py
python tools/check_repository_version.py
python -m unittest discover -s tests -v
python tools/run_skill_tests.py
```

[Воспроизводимый ZIP и attestation](docs/TRUSTED_BUILD.md) · [Проверка содержимого ZIP](docs/CATALOG_VERIFICATION.md) · [CI и защита GitHub](docs/GITHUB_SECURITY.md) · [История версий](CHANGELOG.md).

Исторический подписанный ZIP v0.0.21 независимо проверен; доказательство не переносится на новый пакет. Raw Tier 1 policy не пройдена: замечания не подавляются, ограничения описаны в [security review](docs/SKILLSPECTOR_REVIEW.md). Проверки не являются гарантией отсутствия уязвимостей.

## 05 / Разработка и участие

[Документация](docs/INDEX.md) · [Дорожная карта](docs/ROADMAP.md) · [Правила разработки](AGENTS.md) · [Как участвовать](CONTRIBUTING.md) · [Сообщить о проблеме безопасности](SECURITY.md).

Каталог и навыки имеют отдельные версии; аннотированные теги создаются только после обязательного CI. Не изменяйте опубликованные теги. Русский — основной язык, английский перевод синхронизируется.

MIT · [Лицензия](LICENSE) · [Профиль разработчика](https://github.com/Sashido01)
