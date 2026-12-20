# Deployment notes

This is not a one-click deployment package.

## Local collection and analysis

- Python 3.12
- Install `requirements.txt`
- Copy `profile.example.md` to local `profile.md` only if you want personalized analysis.
- Set `TELEGRAM_CHANNELS` to comma-separated public channel usernames.
- Set `GEMINI_API_KEY` in the process environment.
- Run `python fetch_telegram.py` and then `python analyze.py`.

Runtime files under `data/`, local `profile.md`, and generated `docs/index.html` are ignored by Git.

## Optional outbound messaging

Outbound sender scripts are not included in this public preview. Do not copy production sender modules into this repository until their code, credentials, recipient handling, rate limits, and failure semantics have been separately sanitized and reviewed.

External APIs do not provide a universal exactly-once delivery guarantee.
