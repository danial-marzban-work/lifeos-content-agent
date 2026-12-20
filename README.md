# LifeOS Content Agent

[![Offline tests](https://github.com/danial-marzban-work/lifeos-content-agent/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/danial-marzban-work/lifeos-content-agent/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)

**A self-hosted pipeline for collecting public Telegram posts, analyzing them with Google Gemini, and prioritizing them with deterministic, reader-aware scoring.**

[فارسی](README.fa.md) · [Architecture](docs/ARCHITECTURE.md) · [Setup](docs/DEPLOYMENT.md) · [Synthetic example](docs/EXAMPLE.md) · [Roadmap](ROADMAP.md)

> **Project status: experimental source preview.** This repository is a sanitized, self-hostable codebase—not a hosted service or one-click installer. Its GitHub Actions workflow runs offline tests only. Live collection, Gemini calls, and outbound delivery are not run by CI.

## What it does

1. **Collects** text posts from configured public Telegram channel pages.
2. **Analyzes** posts in bounded batches using Gemini structured output.
3. **Validates** model responses against an application schema.
4. **Scores** eligible posts with deterministic rules, using reader relevance, general importance, practical value, timeliness, credibility, and information density.
5. **Selects and formats** content for local inspection and downstream integration.

The model does not assign the final application score. The application validates model fields and applies its own policy and scoring logic.

## Pipeline

```text
Public Telegram pages
        |
        v
    Collector ------> local JSON posts
        |
        v
 Gemini analysis
        |
        v
 Schema validation
        |
        v
 Deterministic policy + reader-aware scoring
        |
        v
 Selection / local report
```

See the [synthetic example](docs/EXAMPLE.md) for fabricated input and illustrative output. It contains no real channel data.

## Quick start

Requirements: Python 3.12.

```bash
python -m pip install -r requirements.txt
```

Set configuration in your shell (do not commit credentials):

```bash
export TELEGRAM_CHANNELS="public_channel_one,public_channel_two"
export GEMINI_API_KEY="your_api_key"
# Optional: use a local reader profile
cp profile.example.md profile.md
```

Then run:

```bash
python fetch_telegram.py
python analyze.py
```

The collector writes posts to `data/posts.json`; analysis writes to `data/analysis.json`. Runtime data and a personalized `profile.md` are intentionally excluded from Git. On Windows PowerShell, use `$env:TELEGRAM_CHANNELS="..."` and `$env:GEMINI_API_KEY="..."` instead of `export`.

See [Deployment notes](docs/DEPLOYMENT.md) for configuration details. `.env.example` documents variable names; it is not automatically loaded as a dotenv file.

## What is and is not included

| Included in this preview | Not included |
|---|---|
| Telegram public-page collector | Telegram/Bale sender modules |
| Gemini analysis and schema validation | Automated outbound delivery |
| Deterministic scoring and selection | Hosted dashboard or SaaS |
| Local JSON state and utilities | Scheduled production collection |
| Offline tests and release scanner | Fact-checking or truth guarantees |

The private operational project contains additional delivery components and state handling. They are intentionally not part of this sanitized preview.

## Tests

Run the offline test suite and public-release scanner:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
python tools/public_release_audit.py .
```

Tests must not contact Gemini, Telegram, or Bale with real credentials.

## Important limitations

- Telegram collection depends on the structure and availability of public web pages.
- Gemini output may be incomplete or incorrect; schema validation does not independently verify claims.
- Scores are prioritization heuristics, not measures of truth.
- This is a local pipeline, not a multi-user product, hosted service, or general-purpose personal assistant.
- Outbound Telegram and Bale delivery are not implemented in this public preview.

## Privacy and security

Treat source posts and reader profiles as potentially sensitive. Do not commit `data/`, `profile.md`, generated reports, real channel archives, delivery state, bot tokens, API keys, chat IDs, or workflow logs. Read [SECURITY.md](SECURITY.md) before using the project with personal data.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Use synthetic examples in issues and pull requests; never attach private channel archives or credentials.

## License

MIT. See [LICENSE](LICENSE).
