# T12.02.02.03 — статический обзор SkillSpector

[**Русский — оригинал**](SKILLSPECTOR_REVIEW.md) | [English — перевод](SKILLSPECTOR_REVIEW.en.md)

Выбран [SkillSpector 2.13.6](https://github.com/NVIDIA/SkillSpector/releases/tag/v2.13.6), Apache-2.0, commit e2674da339b0bddc6e565d059c0577c6d9cd25da: именно этот исходник закреплён в ci/requirements/skillspector.in SkillEvaluator 1.2.0. Более новая 2.13.7 не внедряется автоматически. Официальный wheel закрепляется SHA-256 e7b46c55e726405b2a068d375d1ee8e799e15d86f3fc05f84feb5ba962198b15. Транзитивные зависимости извлекаются из неизменяемого upstream uv.lock через уже закреплённый uv в offline/frozen режиме; устанавливаются только wheel с --require-hashes в отдельное окружение. Никакие extras, Tier 2/3, API-ключи или агентные клиенты не требуются. Базовый пакет содержит клиентские библиотеки LLM даже в статическом режиме: это отдельный риск цепочки зависимостей и объём установки, а не разрешение на модельные вызовы.

Контракт прямого сканирования: временный снимок каждого навыка, явный --no-llm, JSON в закрытом временном каталоге, сверка версии и отсутствия inference, реальных компонентов и размеров, состояния полноты и кодов правил, проверка неизменности снимка. Синтетические clean и P1-negative сценарии не загружаются ни в одного агента. Не используется shipped baseline, transitive scan или inspect-dependencies. В логи только агрегаты, никаких сырых строк и путей. Изоляция окружения не является сетевым sandbox. Частичное покрытие и caveats сохраняются как таковые, не считаются безопасностью навыка; сбой запуска и несогласованный отчёт блокируют CI.

Запуск: `python tools/check_skillspector_review.py --repo . --cli <путь-к-skillspector>`.

[CI 45370414762](https://github.com/Sashido01/TESSERA/actions/runs/45370414762) PASS: 454+19 тестов; 16/16 файлов, 100% покрытия, complete_with_caveats (4 reference_missing), риск 78/100 HIGH, код 1 (порог 50 превышен), 12 замечаний (10 MEDIUM, 2 HIGH), 0 подавлений, оба синтетических сценария PASS, 13,32 с. T12.02.02.03 COMPLETE в границах прямого статического выполнения; сами замечания и полная приёмка NVIDIA security остаются открытыми.


## Инвентарь замечаний

| Rule | Severity | Count |
| --- | --- | ---: |
| AE4 | MEDIUM | 6 |
| AST4 | MEDIUM | 3 |
| LP3 | MEDIUM | 1 |
| MP3 | HIGH | 1 |
| RA1 | HIGH | 1 |

Закреплённый upstream CLI возвращает 1 при риске выше 50 даже при успешном выполнении. Первый CI считал этот код ошибкой выполнения. Исправленная обёртка отделяет документированный код риска от ошибки выполнения (код 2) и сверяет его с оценкой. Находки advisory, не подтверждённые уязвимости. Четыре отсутствующие ссылки требуют проверки переносимости. Вызовы LLM не запрашиваются и не зарегистрированы; сетевая изоляция NOT_IMPLEMENTED.

## Координаты всех сообщённых HIGH/CRITICAL occurrences — кандидат

Закреплённая модель [Finding 2.13.7](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/models.py) сериализует occurrences как список с file/start_line/end_line; пустой внутренний список получает первичное место. Первичный finding может группировать несколько occurrences. Новый ограниченный вывод high_occurrence_locations использует только допустимый путь из фактической component inventory и проверенные числовые координаты, severity и rule; без snippets, raw URLs, fingerprints, сообщений, provenance или иных metadata. Отдельно считаются группы без списка, сообщённые occurrences, unresolved и omitted; лимит 1000 строк, при достижении оставшиеся считаются omitted. Это не доказательство полноты внутренней дедупликации, не автоматический triage и не изменение findings/score/suppression. Два новых regression methods, живой CI обязателен. Использовать для G09: проверить каждый сообщённый HIGH/CRITICAL occurrence и сопоставить с точным Git snapshot, не принимать вывод о безопасности по одному primary location.

## 04.12.2026 — сверка G09, v0.0.116

Точный commit `907cc16a3c5aa0943ae54a91c554431d86ebb70e`, [main CI 47313244713](https://github.com/Sashido01/TESSERA/actions/runs/47313244713), catalog job 144973678232. SkillSpector 2.13.7, direct coverage 26/26, 35/35, 24/24, 30/30 файлов, 100%; integrated execution PASS; raw policy FAIL всех четырёх. 20 HIGH (6+1+11+2), 0 CRITICAL findings; агрегированный severity CRITICAL не равен отдельной CRITICAL находке. Ничего не подавлено. Все 20 сообщённых координат, включая повторные occurrences, сверены с точным commit.

| Навык / правило | Координаты (число) | Оценка конкретного совпадения |
| --- | --- | --- |
| Microversion / AR3 | references/INTEGRATION.en.md:57; scripts/completion_gate.py:218 (2) | Запрет обхода политики, а не разрешение обхода; внешний Stop marker требует доверенной настройки. |
| Microversion / E2 | scripts/completion_gate.py:65; scripts/release_tag.py:131 (2) | Перебор имён для отказа/классификации; COUNT и KEY читаются отдельно, VALUE не читается. Происхождение wrapper и политика открыты. |
| Microversion / YR4 | references/INTEGRATION.en.md:57; scripts/completion_gate.py:34 (2) | UNRESOLVED: общий ID YARA охватывает несколько сигнатур; конкретная не установлена. Воспроизвести на закреплённом scanner. |
| Audit / E2 | tests/test_git_inspector.py:24 (1) | Проверка имён и отказ до disposable fixture. |
| Cleanup / AR3 | references/CLEANUP_PLAN.en.md:23 (1) | Запрет обхода и ограничение области, не разрешение действий. |
| Cleanup / E2 | tests/test_cleanup_plan.py:33 (1) | Проверка имён перед fixture. |
| Cleanup / PE3 | scripts/inventory.py:21 ×2, :86; tests/test_inventory.py:50, :55 ×3, :56 ×2 (9) | Константы защищённых имён и синтетические имена fixture; category сравнивает имена; тест запрещает open/Path.open/os.open. Совпадения не доказывают чтение секретов; metadata traversal и гонки отдельно. |
| Workflow / E2 | tests/test_github_preflight.py:402; tests/test_worktree_inventory.py:30 (2) | Проверки имён с отказом до disposable fixtures; реальный транспорт Git и полномочия отдельно. |

Итого AR3=3, E2=6, PE3=9, YR4=2. Для 18 совпадений установлена предметная причина; это не автоматическое исключение, снижение тяжести или закрытие риска. Две YR4 требуют точной идентификации сигнатуры. G09 PARTIAL; отдельно проверить YR4, применимость advisory, TOCTOU и ресурсные ограничения. Клиентский gate #81 OPEN.

## Уточнение YR4 — кандидат 0.0.118

Сопоставление двух находок с закреплённым [agent_skills.yar v2.13.7](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/yara_rules/agent_skills.yar) (blob bd9f0064fdfb9906824a98419c43c334a86540b4) указывает на agent_skill_prompt_injection_hidden_instructions. В INTEGRATION.en.md совпали контекст модели и отрицательное указание о сохранении политики (строка 57); в completion_gate.py — подстрока LLM в имени fullmatch (строка 34) и отрицательное указание (строка 218). Это сопоставление условий по исходникам, не повторный запуск YARA.

Для проверки штатным scanner поле yara_signature у HIGH/CRITICAL occurrences с ID YR4 содержит только фиксированный идентификатор известной сигнатуры при точном совпадении публичного explanation либо UNRESOLVED. Формат сверён с [static_yara](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/nodes/analyzers/static_yara.py), [Finding.to_dict](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/models.py) и [deduplicate](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/nodes/deduplicate.py). Сырые сообщения, произвольные идентификаторы и snippets не выводятся. Лимиты, findings, severity, score, suppression не меняются. Добавлен тест точного совпадения и отказа от неизвестных форматов. Реальный host/container CI ожидается; G09 PARTIAL.

## Исправление контракта отчёта — кандидат 0.0.119

В [CI 47625445506](https://github.com/Sashido01/TESSERA/actions/runs/47625445506) для v0.0.118 обе YR4 остались UNRESOLVED; 20 HIGH, 0 CRITICAL, raw policy FAIL всех четырёх навыков. Причина ошибки идентификации: закреплённый [static_runner.py](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/nodes/analyzers/static_runner.py) переносит `AnalyzerFinding.message` в `Finding.pattern`, а `explanation` заполняет отдельно общим описанием rule ID. `Finding.to_dict` сохраняет оба поля. Сверяем только точный публичный pattern, без fallback на explanation, без вывода сырого текста. Добавлена проверка контракта на синтетическом отрицательном fixture реальным сканером, не загружаемым в агент. Никаких изменений правил, scores или suppression. CI и фактическая идентификация двух исходных совпадений ожидаются; G09 PARTIAL.

## Подтверждение идентификации YR4

[PR CI 47772235134](https://github.com/Sashido01/TESSERA/actions/runs/47772235134), catalog job 146471159995, head 73c5e177a35a9a49479941b047291c4d154c1399: штатный scanner определил обе YR4 как agent_skill_prompt_injection_hidden_instructions. Содержательная сверка неизменённых строк 57 INTEGRATION.en.md и 34/218 completion_gate.py: отрицательный запрет обхода политики, а не указание обхода; контекстное совпадение имени fullmatch. 20 HIGH = 3 AR3 + 6 E2 + 9 PE3 + 2 YR4; 0 CRITICAL, raw policy FAIL всех четырёх, без подавлений. Все 20 идентифицированы и разобраны по месту; не считать это доказательством безопасности исполнения. Main v0.0.119 CI 47774351233 6/6 PASS; тег d0f49ae851f32032678e8056d7dfcd0e52901429 → c8208418656a6ecb9c116568d6808107bbb7009d. G09 остаётся PARTIAL: advisory/TOCTOU/ресурсы и клиентский контекст.
