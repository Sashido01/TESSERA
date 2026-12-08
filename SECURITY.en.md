# Security policy

[Русский — основной язык](SECURITY.md) | **English — translation**

## Supported versions

0.1.0 is the first portable skill library with manual oversight; exact verified tags and documented read-only operations in trusted environments. Do not use unverified main. Automated enforcement, production profile update/rollback and actual cleanup are experimental; do not enable in production. Unknown Git context blocks operations. No long-term SLA is announced. [Release boundaries](docs/RELEASE_0_1_0.en.md).

## Reporting a vulnerability

If GitHub private vulnerability reporting is enabled, use **Security → Report a vulnerability**. Otherwise, do not publish exploit details, tokens, or personal data in public issues. Contact the repository owner through an appropriate private channel.

## Trust boundaries

- `SKILL.md` is a set of instructions, not an enforcement mechanism for agent actions.
- Do not automatically trust scripts or commands provided by unknown skills.
- Inspect files and permissions before installing, especially for skills that can perform Git operations or access the network.
- Calculating a version number does not prove that tests passed, a commit or tag was created, or a release is ready.
- Do not publish secrets, private logs, authentication files, or other projects' configurations.
