# UP02 — production-обновление Codex Desktop / Windows

[**Русский — оригинал**](PROFILE_UPDATE_PRODUCTION.md) | [English — перевод](PROFILE_UPDATE_PRODUCTION.en.md)

P0, #159. Случай владельца: две старые pinned и две floating main копии; открытый Codex. Это сообщение владельца, не независимое наблюдение текущего профиля. Переиспользуем [план UP02](PROFILE_UPDATE_PLAN.md) и транзакционные библиотеки. До отдельной приёмки общий профиль BLOCKED.

## P01 — инвентаризация метаданных (кандидат)

`python -B tools/profile_update_inspect.py --agents-root <absolute-.agents> --resolution <absolute-resolver-json>`. Выбрать update и --all или --skill в существующем resolver; передать его сохранённый результат. Корень должен существовать с обычным skills/; read-only, не штатный production CLI. Вывод: target version/pin/tree, observed version/source/ref/pin/tree/repository ID (только известные источники и refs), согласованность lockfile. Старое имя — исторический alias, не сетевой маршрут. Отдельно floating main: upstream gh v2.105.0 опускает github-pinned и pinnedRef (см. [frontmatter](https://github.com/cli/cli/blob/v2.105.0/internal/skills/frontmatter/frontmatter.go), [lockfile](https://github.com/cli/cli/blob/v2.105.0/internal/skills/lockfile/lockfile.go)). Строгий текущий pin verifier не изменён.

Инструмент читает только VERSION и SKILL.md выбранных папок и общий lockfile, не открывает прочие файлы, не выводит произвольные metadata, тексты, локальные пути, даты или соседние записи. Использует существующие безопасные metadata/read_file, alias checks, проверку lockfile и ограничение чтения; повторно наблюдает roots/files/lock. Не гарантирует атомарность или отсутствие конкурентного writer. Не создаёт staging/backup, не вызывает gh, не исполняет навыки. INSTALL_CANDIDATE означает только наблюдаемое отсутствие папки и записи, не разрешение. Даже совпадающие pin/tree metadata не дают SKIP/UPDATE: локальные изменения и список затрагиваемых файлов пока NOT_VERIFIED. Exit 0 — нет BLOCKED в метаданных, 1 — минимум один BLOCKED, 2 — недоступный/некорректный общий вход. Не запускать apply или удалять папки на основании отчёта.

## Следующий шаг

P02: установить доверенный исторический commit/tree для каждой legacy копии, сопоставить raw bytes/modes с фактическим gh staging и lock; неизвестный tree/изменения BLOCKED. Floating main не разрешать по текущей main. После доказательства provenance расширить существующий preflight и lock planner отдельным migration contract, включая тот же номер с изменением только metadata, без ослабления обычного запрета downgrade. P03–P07: тонкая команда, эксклюзивность, recovery, hot-swap или WAITING_RESTART и независимая Windows Desktop приёмка по #159. Нативный профиль не изменён. Тесты кандидата ожидают CI.
