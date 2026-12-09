# Автоматизация публикации TESSERA

[**Русский — оригинал**](RELEASE_AUTOMATION.md) | [English — перевод](RELEASE_AUTOMATION.en.md)

Issue #146, версия 0.1.1 — инфраструктура и миграция имени владельца. [Единый стандарт](RELEASE_AUTOMATION_STANDARD.md). Статус: кандидат, реальная публикация NOT_VERIFIED. Тег v0.1.0 остаётся на 865086dbb30154594fd32ec034624ed32d8f82af; exact main CI 48171283144 SUCCESS. Первоначальный intent был на этот выпуск, а не на 0.1.1. После переименования владельца его временно исключили из PR: workflow внутри неизменяемого v0.1.0 содержит прежнее условие владельца, поэтому нельзя гарантировать новую аттестацию. Восстановление публикации требует отдельного явного решения и подтверждённого происхождения; не менять существующие теги.

## Работа

Изменить `.github/release-intent.json` только в явном релизном PR. Схема 1: mode existing-tag, version, publish=true, commit, tag_object, ci_run_id. Для нового выпуска вместе с исходниками допустим mode current, version, publish=true и schema_version=1; SHA и CI определяются после принятия main, точный тег обязателен. Остальные поля запрещены. Не изменять intent при обычной микроверсии.

[Workflow](../.github/workflows/release-automation.yml) запускается только push в main с изменением intent. Gate ожидает успешный exact CI контроллера и проверяет target; sign получает отдельный actions:write, находит/запускает exact tag signer, не подписывает main. Publish использует отдельный token contents:write, сверяет подписанный ZIP с независимой сборкой из Git archive без исполнения целевого кода, проверяет manifest и provenance, notes RU/EN, SHA-256, draft и финальную immutable publication. CLI закреплён SHA-256. Существующий immutable Release только проверяется; существующий draft или неоднозначный signing run — BLOCKED. Повторять только конкретный отказ после проверки фактического состояния; никаких force или clobber.

## Однократная настройка

Сначала штатный GITHUB_TOKEN используется для GET immutable-releases. Если GitHub отказывает (Administration: Read), владелец создаёт fine-grained PAT только для TESSERA, Administration: Read и обязательное Metadata: Read, без прав записи, с ограниченным сроком действия. В Settings → Environments создать release-publish, Deployment branches and tags → Selected branches and tags → единственное правило Branch main (без tag rules). Сохранить только в Environment secret RELEASE_SETTINGS_READ_TOKEN, не в Repository secrets; не передавать в чат, файлы, командный вывод. Контроллер проверяет политику среды по API и использует ключ исключительно для GET настройки; write-операции через GITHUB_TOKEN. Если секрет отсутствует или GET не подтверждает enabled=true, публикация BLOCKED до draft. Настройку immutable владелец ранее подтвердил, свежая проверка обязательна. Не изменять rulesets или параметры безопасности автоматически. [Ручная процедура](IMMUTABLE_RELEASE.md) остаётся действующей.

Для приёмки проверить негативные unit fixtures, PR/main CI контроллера, actual signing run и download, read-only проверку immutable, draft и финальную attestation. Это не сертификат других репозиториев и не разрешение на нативное deployment. Не считать workflow работающим только из-за наличия YAML.
