# Contributing

Contributions are welcome. Use synthetic channel names, post IDs, and message content only. Never include tokens, chat IDs, private messages, personal profiles, or operational logs.

## Development

Use Python 3.12:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

All automated tests must be deterministic and offline. Do not call Gemini, Telegram, or Bale with real credentials from tests.

Pull requests should explain the problem, implementation trade-offs, regression tests, and documentation updates. Do not weaken safety checks without explaining why.
