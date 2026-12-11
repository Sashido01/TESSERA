# UP02 — production-обновление Codex Desktop / Windows

[**Русский — оригинал**](PROFILE_UPDATE_PRODUCTION.md) | [English — перевод](PROFILE_UPDATE_PRODUCTION.en.md)

P0, #159. Случай владельца: две старые pinned и две floating main копии; открытый Codex. Это сообщение владельца, не независимое наблюдение текущего профиля. Переиспользуем [план UP02](PROFILE_UPDATE_PLAN.md) и транзакционные библиотеки. До отдельной приёмки общий профиль BLOCKED.

## P01 — инвентаризация метаданных (кандидат)

`python -B tools/profile_update_inspect.py --agents-root <absolute-.agents> --resolution <absolute-resolver-json>`. Выбрать update и --all или --skill в существующем resolver; передать его сохранённый результат. Корень должен существовать с обычным skills/; read-only, не штатный production CLI. Вывод: target version/pin/tree, observed version/source/ref/pin/tree/repository ID (только известные источники и refs), согласованность lockfile. Старое имя — исторический alias, не сетевой маршрут. Отдельно floating main: upstream gh v2.105.0 опускает github-pinned и pinnedRef (см. [frontmatter](https://github.com/cli/cli/blob/v2.105.0/internal/skills/frontmatter/frontmatter.go), [lockfile](https://github.com/cli/cli/blob/v2.105.0/internal/skills/lockfile/lockfile.go)). Строгий текущий pin verifier не изменён.

Инструмент читает только VERSION и SKILL.md выбранных папок и общий lockfile, не открывает прочие файлы, не выводит произвольные metadata, тексты, локальные пути, даты или соседние записи. Использует существующие безопасные metadata/read_file, alias checks, проверку lockfile и ограничение чтения; повторно наблюдает roots/files/lock. Не гарантирует атомарность или отсутствие конкурентного writer. Не создаёт staging/backup, не вызывает gh, не исполняет навыки. INSTALL_CANDIDATE означает только наблюдаемое отсутствие папки и записи, не разрешение. Даже совпадающие pin/tree metadata не дают SKIP/UPDATE: локальные изменения и список затрагиваемых файлов пока NOT_VERIFIED. Exit 0 — нет BLOCKED в метаданных, 1 — минимум один BLOCKED, 2 — недоступный/некорректный общий вход. Не запускать apply или удалять папки на основании отчёта.

## Следующий шаг

P02: установить доверенный исторический commit/tree для каждой legacy копии, сопоставить raw bytes/modes с фактическим gh staging и lock; неизвестный tree/изменения BLOCKED. Floating main не разрешать по текущей main. После доказательства provenance расширить существующий preflight и lock planner отдельным migration contract, включая тот же номер с изменением только metadata, без ослабления обычного запрета downgrade. P03–P07: тонкая команда, эксклюзивность, recovery, hot-swap или WAITING_RESTART и независимая Windows Desktop приёмка по #159. Нативный профиль не изменён. Тесты кандидата ожидают CI.

## P02 — явный исторический pin до появления CATALOG.json (кандидат)

`python -B tools/catalog_index.py history --gh <absolute-gh> --skill microversion-release --skill-version 0.0.6 --anchor-version 0.0.88 --recorded-tree <observed-tree>`. Аналогично project-audit 0.0.6 / anchor 0.0.86. Передать фактическое заявленное дерево из read-only inventory; исторические anchor версии подтверждены в #159. Режим history — только для явного независимого skill tag и root tag на одном commit без CATALOG.json. Повторно сверяет оба annotated refs, VERSION корня и навыка, дерево и SKILL.md; использует общее ядро read-only Git observation нормального resolver без fallback. При наличии индекса использовать обычный resolve (например, Project Audit 0.0.6 через 0.0.95).

HISTORICAL_PIN_OBSERVED не является RESOLVED и намеренно отклоняется существующим preflight. Проверка supplied tree против доверенного API ещё не доказывает repo identity, все raw bytes/modes, local provenance, lock, применимость или свежесть каталога. Не переносить доказательство на floating main, не выдавать install/apply authority. Следом — проверенное получение raw tree и безопасная миграция gh metadata. Восемь новых synthetic регрессий ожидают CI; прежний resolver и его тесты должны остаться совместимыми.

## P02 — получение raw исторического дерева (кандидат)

`python -B tools/catalog_raw.py --gh <absolute-gh> --operation update --history --skill microversion-release --skill-version 0.0.6 --anchor-version 0.0.88 --recorded-tree <observed-tree> --destination <new-private-stage>`. Destination — новый каталог вне рабочего профиля с эксклюзивным родителем; не переиспользовать существующую папку. Актуальный pin и обычный install не меняются. Режим history только для одного явно выбранного исторического навыка; нельзя совместить с --all или --version.

Повторно получает исторический anchor и pin через существующий resolver, использует тот же ограниченный Git object downloader, проверку SHA-1 blob/tree, режимов, путей, размеров и итогового дискового snapshot, перепроверяет оба refs перед записью. Никакого фиктивного индекса или RESOLVED. HISTORICAL_RAW_STAGE_VERIFIED подтверждает raw bytes против наблюдаемого skill tree; не доказывает авторизацию, содержимое установленной папки, gh metadata, lockfile, изоляцию, identity хоста или атомарность. Не выполняет код навыка. При прерывании staging не считается принятым, существующие каталоги не перезаписываются. CLI использует один ограниченный transport для обеих фаз; при исчерпании бюджета — отказ. Семь новых synthetic регрессий ожидают CI. Дальше — сравнение локального skill tree с допустимым gh преобразованием и historical lock, отдельно floating main.

## P02 — сравнение исторической pinned копии (кандидат)

`python -B tools/gh_stage.py --raw <verified-raw-stage> --stage <observed-skills-root> --history --gh <absolute-gh> --skill microversion-release --skill-version 0.0.6 --anchor-version 0.0.88 --recorded-tree <observed-tree> --source <observed-known-repo>`. Только read-only, один skill. Источник выбирается из canonical TalonSQU/TESSERA и исторического alias, заданного в catalog_index.LEGACY_REPO; alias используется исключительно для точного сравнения заголовка, не как сетевой адрес. Перепроверяет оба исторических тега до и после сравнения. Использует общий ограниченный инвентаризатор, Git tree и сравнение всех файлов/режимов; допускает только существующее проверяемое преобразование gh frontmatter. Не читает содержимое лишних файлов установленной копии. Обычный verify по-прежнему требует canonical pinned metadata. Floating main намеренно не поддержан этим режимом.

HISTORICAL_GH_BYTES_MATCH — только совпадение проверяемой копии с историческим деревом по указанной модели преобразования gh. Не подтверждает lockfile, эксклюзивность, атомарность, авторизацию или фактическое обнаружение Codex Desktop; не разрешает замену. Семь новых synthetic регрессий ожидают CI. Следом — связать сравнение с повторной проверкой lockfile и наблюдаемым состоянием, затем отдельное доказательство floating main.


## P02 — исторический pin и lock в одном наблюдении (кандидат)

`python -B tools/profile_update_inspect.py --agents-root <absolute-.agents> --resolution <exact-single-update-json> --history-raw <verified-raw-stage> --gh <absolute-gh> --anchor-version <historical-root-version>`. Только один явно выбранный pinned skill; raw stage вне всего .agents. Сверяет canonical repository ID через тот же ограниченный GitHub transport, observed metadata/lock, полное содержимое и допустимое преобразование gh через существующий verify_history, затем повторно repository ID, профиль, lock и корни. Два последовательных наблюдения не доказывают эксклюзивность или атомарность. Не читает лишние файлы, не пишет в профиль, не создаёт baseline из локальной копии.

HISTORICAL_PIN_PROFILE_MATCH связывает сравнение bytes/modes с наблюдаемым lock digest и известным источником. Target resolution предоставлен оператором; подлинность/свежесть цели NOT_VERIFIED. Старшая установленная версия, конфликт дерева при одинаковой версии, неверный ID, lock mismatch, floating main и изменение состояния блокируются. SAME_VERSION_REVIEW не SKIP и не автоматическое разрешение metadata-only update. Decision BLOCKED / MIGRATION_PLAN_REQUIRED и apply_authorized false сохраняются даже при exit 0 (успешное наблюдение). Десять новых регрессионных сценариев используют реальные временные файлы и подменённый upstream observer; нативная проверка не заменяется fixture. Следом — отдельный floating proof и контракт migration. Тесты кандидата NOT_RUN.


## P02 — исторический witness для floating main (кандидат)

`python -B tools/catalog_index.py floating --gh <absolute-gh> --skill <id> --skill-version <observed-version> --anchor-version <older-root-version> --recorded-tree <observed-tree> --observed-ref main`. Явный исторический аннотированный root tag, версия корня/навыка и заявленное дерево должны совпасть. Проверяет canonical repository ID и через bounded GitHub compare двух exact commit SHA доказывает, что witness — предок наблюдаемого main, а не текущий HEAD; повторно наблюдает main и tag. Из текущего main не получает baseline. Не устанавливает точный commit первоначальной установки: совпадение tree могло существовать в нескольких commits. При отсутствии старого witness, движении refs или несовпадении — BLOCKED. Семь новых synthetic регрессий, NOT_RUN. Далее raw acquisition, floating frontmatter/lock и нативное наблюдение. Не расширяет обычный resolver.


## P02 — получение raw дерева floating main (кандидат)

`python -B tools/catalog_raw.py --operation update --history --floating --observed-ref <main-or-refs/heads/main> --skill <id> --skill-version <observed-version> --anchor-version <older-root-version> --recorded-tree <observed-tree> --gh <absolute-gh> --destination <new-private-stage>`. Перед созданием staging повторно сверяет tag, main и repository ID; те же проверки raw bytes, modes, путей и лимитов, без overwrite. HISTORICAL_FLOATING_RAW_STAGE_VERIFIED не разрешает apply и не устанавливает первоначальный commit установки. Три дополнительных fixture-регрессии NOT_RUN. Далее — сравнение floating metadata и lock.


## P02 — сравнение floating main (кандидат)

`gh_stage.py --history --floating --observed-ref <main-or-refs/heads/main> --raw <verified-raw-stage> --stage <observed-skills-root> --gh <absolute-gh> --skill <id> --skill-version <observed-version> --anchor-version <older-root-version> --recorded-tree <observed-tree> --source <observed-known-repo>`. Сравнивает все bytes/modes с независимо подтверждённым историческим witness, требует отсутствие github-pinned, сверяет разрешённые source и ID, повторно наблюдает witness и main. Обычная pinned проверка не ослаблена. Четыре fixture-регрессии NOT_RUN. HISTORICAL_FLOATING_GH_BYTES_MATCH не доказывает lockfile или исходный commit установки и не разрешает apply.


## P02 — связь floating main с lock (кандидат)

После verified raw staging использовать `python -B tools/profile_update_inspect.py --agents-root <absolute-.agents> --resolution <exact-single-update-json> --history-raw <verified-raw-stage> --gh <absolute-gh> --anchor-version <older-root-version> --floating`. Выбирает ref из наблюдаемого профиля, сравнивает raw/installed без github-pinned, требует согласованный floating lock без pinnedRef и повторно наблюдает witness, repository ID, профиль и lock. Результат HISTORICAL_FLOATING_PROFILE_MATCH не устанавливает первоначальный commit установки; apply_authorized false, decision BLOCKED / MIGRATION_PLAN_REQUIRED. Три дополнительных fixture-регрессии NOT_RUN. Требуются реальные recorded trees, подбор независимого witness и отдельный migration contract.

## P02 — проверенные исторические witnesses и границы изоляции

11.12.2026: OWNER_REPORT содержит recorded tree четырёх старых установок. Независимая сверка GitHub подтверждает следующие исторические anchor/tag/commit/tree; все commits достижимы из main c71862ec662e6be9038d9a47d82329cafd9ee25a. Это не доказательство исходного commit установки или фактических локальных bytes/lock.

| Skill | Версия | Root tag | Commit | Tree |
| --- | --- | --- | --- | --- |
| microversion-release | 0.0.6 | v0.0.88 | 015bed7f9eaf344b59e699a4b607c0e21b86f608 | 12aebcae998b098a1e7d3c5f1fadd8bcd2b096e7 |
| project-audit | 0.0.6 | v0.0.86 | 0b207f09bb9fca7cf5525d6b35a1919e1d316515 | 50d3f3dee94f1ceff9df343ef34689caf99ca184 |
| project-cleanup | 0.0.2 | v0.0.92 | 7ace18df60412f98cc84835a6ad81d4c36414683 | cb41049a3ff565ae3f2fb7e5582837cc620c1477 |
| repository-workflow | 0.0.3 | v0.0.91 | 85bd362067b5a2c8dc94ab0a550990281b80d1ee | 747474aff7e872c31285c1053f59eabd652fe9be |

Последние два witness применимы к floating main только после наблюдения фактического ref и повторной проверки canonical repository ID, ancestry и refs. Lock coherence и bytes старых копий NOT_VERIFIED. Кандидат повторно сверяет raw/installed snapshots после сетевых проверок, до итогового lock/metadata recheck; лишние локальные файлы блокируют чтение их содержимого. Три регрессии persistent changes NOT_RUN. Это не атомарный snapshot и не migration authority.

Чистая установка v0.1.1 через gh 2.105.0 подтверждена OWNER_REPORT (115 файлов). Отрицательный контроль Codex CLI 0.166.0 app-server skills/list обнаружил все четыре старых навыка из реального user scope, несмотря на отдельный CODEX_HOME. Изоляция процесса не равна изоляции runtime. Не повторять этот способ как чистый runtime, не менять основной профиль и не переносить credentials. Для независимого runtime требуется отдельно разрешённая Windows test account/VM либо доказанный эквивалент. Desktop и активация модели не подтверждены; #159.

## P02 — отдельный read-only план миграции (кандидат)

`tools/profile_migration.py:plan` — библиотечная функция, не команда apply. Принимает доверенный bounded GitHub transport, явно выбранную версию каталога, карту skill ID → (historical root version, verified raw root), текущий .agents, отдельный staging .agents с реальной canonical pinned gh установкой и target raw root. Все корни проверяются на непересечение. Не устанавливает навыки и не создаёт staging. Повторно разрешает exact target через существующий resolver, проверяет canonical repository ID, обе независимые копии и lock entries, исторические refs и для floating — наблюдаемый main. После сетевых проверок повторно сверяет полные snapshots всех выбранных пар и оба lockfile. Лишние файлы установленной копии блокируются до чтения содержимого. Бюджет API/чтения ограничен; при превышении отказ, не ослабление проверки.

HISTORICAL_MIGRATION_PLAN_ONLY не совместим с обычным apply manifest. UPGRADE_REVIEW или SAME_VERSION_METADATA_REVIEW: одинаковая версия допустима только при точном совпадении raw tree и raw snapshot (включая режимы) и отличии проверенных установленных snapshots (поддерживаемая gh metadata трансформация); downgrade, другой tree при той же версии, отсутствие/конфликт lock или отсутствие изменений блокируются. В памяти рассчитывается detached lock с сохранением unselected entries и installedAt, наружу — только digest, не bytes lock. Plan SHA-256 связывает выбранные IDs, observed metadata, old/new digests, исторические и целевые pins, profile fingerprint и три lock digest; не является согласием владельца. BLOCKED / MIGRATION_APPLY_NOT_IMPLEMENTED, apply_authorized false, publication, exclusivity, Desktop NOT_VERIFIED, snapshot_atomic false. Обычные profile_plan, batch manifest, lock.plan, запрет downgrade не изменены. 14 synthetic регрессий ожидают CI (один mode case только POSIX). Реальный Windows lock, исторические bytes, runtime изоляция и migration recovery требуют отдельной приёмки. #159.

## P02 — диагностика расхождений lockfile (кандидат)

11.12.2026 OWNER_REPORT: четыре исторические копии проверены принятыми инструментами v0.1.13 против независимых GitHub-деревьев. project-audit: HISTORICAL_PIN_PROFILE_MATCH; microversion-release, project-cleanup и repository-workflow: исторические bytes совпали по gh_stage, но инспектор остановился на UPDATE_LOCK_MISMATCH. Четыре выбранных каталога и lockfile сохранили snapshot; весь профиль и эксклюзивность не доказаны. Список процессов менялся. Причины расхождений по полям пока не представлены; не предполагать alias, устаревший hash или формат gh как установленную причину.

В `profile_update_inspect.py` при UPDATE_LOCK_MISMATCH добавлены lock=MISMATCH и lock_diagnostics: состояние объекта, статусы фиксированных полей, число неизвестных полей без их имён. MATCH для installedAt/updatedAt означает только соответствие существующему ограничению типа и длины, не подлинность даты. KNOWN_ALTERNATIVE_SOURCE означает отличие от ожидаемого имени/URL при совпадении с другим известным источником; это не автоматическое разрешение migration. Никаких значений lock, произвольных ключей, соседних записей и новых файлов. Старый строгий предикат, код отказа, запрет apply и recheck сохранены. Шесть дополнительных synthetic регрессий ожидают CI; существующий тест hash conflict расширен. Следующее действие — получить минимальные field classifications из реального профиля, не исправлять lock до отдельного доказанного контракта. #159.

## P02 — общий lockfile: воспроизводимый конфликт scope (кандидат)

OWNER_REPORT 11.12.2026 уточнил: source/sourceUrl всех четырёх выбранных копий совпадают с фактическим SKILL.md; положительный контроль project-audit согласован. microversion-release — неизвестные hash/pin, project-cleanup — неизвестные hash/pin, repository-workflow — исторический hash, неизвестный pin. Ни один конфликт не сопоставлен с проверенным Release target или другой известной версией. Установка в другой каталог из основного окружения NOT_VERIFIED. Исторические bytes 4/4 PASS по отчёту, lock 1/4; причина появления записей не доказана. Не восстанавливать неизвестные значения автоматически.

В исходниках gh v2.105.0 lockfile индексируется именем навыка в общем os.UserHomeDir, независимо от --dir. Добавлен отдельный шаг в существующую live-приёмку gh v2.106.1: старая pinned копия в disposable .agents/skills; другой точный pin того же навыка в новом --dir при том же HOME; сравнение обоих независимых деревьев, неизменность старых файлов, фактическое изменение общей записи, строгий BLOCKED инспектора и неизменность lock другого HOME. Проверка выполняется только в существующих временных CI fixtures, после обычной транзакционной приёмки. Один дополнительный настоящий install, без нового workflow, без --force, без ремонта lock. Результат ожидает exact CI. DISPOSABLE_PASS доказывает механизм коллизии на fixture, но не причину реальных конфликтов, runtime isolation или production readiness. Следующий этап требует раздельного решения для unknown/shared lock и новой независимой приёмки; #159.
