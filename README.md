# LifeOS Content Agent

An experimental, self-hostable content-analysis pipeline for public Telegram channels. It collects posts, asks Google Gemini for structured analysis, and applies deterministic scoring and filtering rules.

> **Status:** Experimental public source preview. This repository is a clean export, not a one-click hosted service. The default workflow is offline CI only. No live collection, Gemini analysis, or outbound message delivery runs automatically.

## Capabilities

- Collect text posts from configured public Telegram channel pages.
- Analyze posts in bounded batches with Gemini.
- Validate structured model output and calculate deterministic quality scores.
- Prioritize content using relevance, importance, practical value, timeliness, credibility, and information density.
- Keep local JSON state and inspect results with offline utilities.

## Architecture

```text
Public Telegram pages -> collector -> local JSON
                                  -> Gemini analysis
                                  -> schema validation + deterministic policy
                                  -> local report
```

See [Architecture](docs/ARCHITECTURE.md), [Deployment](docs/DEPLOYMENT.md), [Synthetic example](docs/EXAMPLE.md), [Roadmap](ROADMAP.md), and [Security](SECURITY.md).

## Quick start

1. Use Python 3.12.
2. Install dependencies: `python -m pip install -r requirements.txt`.
3. Set `TELEGRAM_CHANNELS` to comma-separated public channel usernames.
4. Set `GEMINI_API_KEY` in your process environment.
5. Optionally copy `profile.example.md` to local `profile.md` and customize it with only information you consent to send to the model.
6. Run `python fetch_telegram.py`, then `python analyze.py`.

The collector writes to `data/posts.json`; analysis writes to `data/analysis.json`. These are local runtime files and are intentionally ignored by Git. See `.env.example` for the names of supported environment variables; it is a reference file, not an automatically loaded dotenv file.

## Delivery status

Outbound Telegram and Bale sender modules are intentionally excluded from this public preview. The private operational repository contains additional delivery components and state handling; they are not copied here until separately sanitized and reviewed.

## Tests

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

Tests are intended to be offline. They must not call Gemini, Telegram, or Bale with real credentials.

## Limitations

- Collection depends on Telegram's public web page structure and availability.
- Model output can be incomplete or wrong; validation and scoring do not establish factual truth.
- Scoring is a prioritization heuristic, not a factuality guarantee.
- Telegram and Bale APIs do not provide a universal exactly-once delivery guarantee.
- This is not a multi-user SaaS, hosted dashboard, or general-purpose personal assistant.

## Privacy and security

Do not publish `data/`, `profile.md`, generated reports, real channel archives, delivery ledgers, bot tokens, API keys, chat IDs, or workflow logs. See [SECURITY.md](SECURITY.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Use synthetic examples only.

## License

No license has been selected yet. All rights are reserved by default until the owner adds an explicit license. See [LICENSE_DECISION.md](LICENSE_DECISION.md).
