# First public release checklist

This checklist is a release gate, not evidence that publication has happened.

## Before changing visibility

- [ ] Owner explicitly approves changing this repository from Private to Public.
- [ ] Re-run the public-release scanner on the exact candidate commit.
- [ ] Review the complete commit history and repository contents for private data, credentials, personal profiles, channel archives, and operational state.
- [ ] Confirm the private operational repository remains separate.
- [ ] Fresh-clone setup succeeds on Python 3.12 using documented commands.
- [ ] Offline test suite and scanner pass on the exact candidate commit.
- [ ] Review README claims against code that is actually present.
- [ ] Confirm no live workflow, secret, schedule, or outbound sender was introduced.
- [ ] Owner accepts that repository history, commit metadata, and the configured public email may become visible.

## First tag and release

Recommended initial version: `v0.1.0` (experimental preview), only after the gates above pass.

Suggested release title: `LifeOS Content Agent v0.1.0 — Experimental Preview`

Release notes should state:
- public Telegram page collection;
- Gemini structured analysis and schema validation;
- deterministic reader-aware scoring and selection;
- offline CI and synthetic example;
- explicit exclusions: no Telegram/Bale sender, hosted service, production scheduler, or fact-checking guarantee;
- Python 3.12 and Gemini API key requirements.

Do not describe this as production-ready or a stable 1.0 release.

## After publication

- [ ] Verify the public repository page, README rendering, license detection, topics, and CI badge.
- [ ] Create the first GitHub Release from the exact reviewed tag.
- [ ] Publish the technical walkthrough and announcement from `docs/LAUNCH_COPY.md`.
- [ ] Monitor issues and respond with reproducible guidance.
- [ ] Track fresh-clone setup success, first successful local analysis, useful bug reports, and external contributions—not stars alone.

## Current tool limitation

The connected GitHub tools currently support repository reads and file/branch/PR operations, but do not expose repository visibility/settings updates or release/tag creation. Those steps must be performed in GitHub's UI unless an authorized write integration is added. Never use a workaround that changes visibility without explicit owner approval.
