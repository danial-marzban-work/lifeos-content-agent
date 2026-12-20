# Launch plan

Do not switch this repository to public until every release gate in `PUBLIC_EXPORT_MANIFEST.md` is satisfied and the owner explicitly approves publication.

## Positioning

Describe the product narrowly and accurately:

> A self-hosted Telegram content-analysis pipeline that uses Gemini and deterministic scoring to help filter noisy public-channel feeds.

Do not position it as a complete LifeOS assistant, a hosted product, a fact-checking service, or a guaranteed delivery platform.

## Launch sequence

1. **Private preview:** finish security, privacy, dependency, installation, and clean-history checks.
2. **Public source release:** publish a concise README, screenshots or a synthetic demo, license, security policy, and tagged release.
3. **Technical walkthrough:** explain the pipeline, scoring dimensions, policy boundaries, failure handling, and known limitations.
4. **Community feedback:** invite specific feedback on source parsing, scoring quality, and setup friction.
5. **Maintenance:** respond to issues, publish reproducible fixes, and keep CI green before promoting new features.

## Success metrics

Track:
- successful fresh-clone setup rate;
- first successful local analysis run;
- issues with reproducible reports;
- external contributors and merged contributions;
- release adoption and returning users.

Stars and social impressions are secondary signals, not product validation.

## Promotion rules

- No purchased stars, engagement pods, mass DMs, or repetitive self-promotion.
- Follow each community's self-promotion rules.
- Share a working demo and technical lessons, not generic launch hype.
- Disclose experimental status and operational limitations.
