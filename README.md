# LifeOS Content Agent

An experimental, self-hostable content-intelligence pipeline for public Telegram channels. It collects posts, asks Google Gemini for structured analysis, applies deterministic scoring and filtering rules, and can optionally deliver selected summaries to Telegram or Bale.

> **Status:** Experimental public source preview. This repository is a clean export, not a one-click hosted service. The default workflow is offline CI only. No live collection, Gemini analysis, or message delivery runs automatically.

## Capabilities

- Collect text posts from configured public Telegram channel pages.
- Analyze posts in bounded batches with Gemini.
- Validate structured model output and calculate deterministic quality scores.
- Prioritize content using relevance, importance, practical value, timeliness, credibility, and information density.
- Optionally send selected summaries to Telegram or Bale using explicitly configured credentials.
- Keep local JSON state and inspect results with offline utilities.

## Architecture

```text
Public Telegram pages -> collector -> local JSON
                                  -> Gemini analysis
                                  -> schema validation + deterministic policy
                                  -> optional Telegram / Bale delivery
```

See [Architecture](docs/ARCHITECTURE.md), [Deployment](docs/DEPLOYMENT.md), and [Security](SECURITY.md).

## Quick start (local, collection and analysis)

1. Use Python 3.12.
2. Install dependencies: `python -m pip install -r requirements.txt`.
3. Copy `profile.example.md` to `profile.md` and customize it with only information you intentionally want to send to the model.
4. Set `TELEGRAM_CHANNELS` to a comma-separated list of public channel usernames.
5. Set `GEMINI_API_KEY` only in your environment (never in a file committed to Git).
6. Run `python fetch_telegram.py`, then `python analyze.py`.

The collector writes to `data/posts.json`; analysis writes to `data/analysis.json`. These files are local runtime data and are intentionally ignored by Git.

## Optional delivery

Telegram and Bale delivery scripts are included but are not run by CI. Configure the relevant bot token and destination chat ID as environment variables, review the recipient carefully, and invoke the sender manually only after testing with synthetic data and a dedicated test destination. Never commit credentials or real delivery records.

## Tests

`python -m pip install -r requirements.txt -r requirements-dev.txt`

`python -m pytest -q`

Tests are intended to be offline. They must not call Gemini, Telegram, or Bale with real credentials.

## Limitations

- Collection depends on Telegram's public web page structure and availability.
- Model output can be incomplete or wrong; validation and scoring do not establish factual truth.
- Scoring is a prioritization heuristic, not a recommendation or guarantee.
- Telegram and Bale APIs do not provide a universal exactly-once delivery guarantee.
- GitHub Actions schedules are best-effort.
- This is not a multi-user SaaS, hosted dashboard, or general-purpose personal assistant.

## Privacy and security

Do not publish `data/`, `profile.md`, generated reports, real channel archives, delivery ledgers, bot tokens, API keys, chat IDs, or workflow logs. See [SECURITY.md](SECURITY.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Use synthetic examples only.

## License

No license has been selected yet. All rights are reserved by default until the owner adds an explicit license. See [LICENSE_DECISION.md](LICENSE_DECISION.md).
