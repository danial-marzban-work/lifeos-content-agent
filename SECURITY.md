# Security Policy

This project may process public message content, a local reader profile, API credentials, and optional outbound messages.

Do not publish credentials, private message content, or exploit details in an issue. Use GitHub private vulnerability reporting if enabled; otherwise contact the owner privately.

- Store API keys and bot tokens in environment variables or a secret manager.
- Never commit `data/`, `profile.md`, generated reports, delivery ledgers, chat IDs, tokens, or workflow logs.
- Treat reader profiles and collected content as private.
- Never use real credentials in tests.
- Keep CI offline; do not add live provider calls to pull-request tests.
- Review workflow permissions and recipients before enabling real-send workflows.
- Rotate any credential suspected of exposure.

Deleting a secret in a later commit does not remove it from earlier commits. Public releases require a clean history scan.
