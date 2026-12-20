# Launch copy (drafts)

These drafts are for use only after the repository is intentionally made public and the owner has verified the release. They describe the current experimental preview, not the private operational system.

## Short English announcement

> I’ve published an experimental, self-hosted Telegram content-analysis pipeline.
>
> It collects posts from public Telegram channel pages, analyzes them with Google Gemini, validates structured output, and applies deterministic, reader-aware scoring to help prioritize what is worth reading.
>
> The repository includes the collector, analysis/scoring core, offline tests, and a synthetic example. It does **not** include automated Telegram/Bale delivery, a hosted service, or fact-checking guarantees.
>
> I’m looking for practical feedback on setup friction, source parsing reliability, and whether the scoring dimensions are useful.
>
> Repository: [link]

## Short Persian announcement

> نسخه آزمایشی و قابل اجرای شخصیِ یک خط لوله تحلیل محتوای کانال‌های عمومی تلگرام را منتشر کرده‌ام.
>
> این پروژه پست‌ها را جمع‌آوری می‌کند، با Google Gemini تحلیل ساختاریافته انجام می‌دهد و با قواعد قطعی و متناسب با پروفایل خواننده، محتوا را اولویت‌بندی می‌کند.
>
> کد جمع‌آوری، هسته تحلیل و امتیازدهی، تست‌های آفلاین و یک نمونه کاملاً ساختگی در مخزن قرار دارند. ارسال خودکار به تلگرام یا بله، سرویس میزبانی‌شده و تضمین راستی‌آزمایی خبر جزو این نسخه نیستند.
>
> از بازخورد فنی درباره دشواری راه‌اندازی، پایداری جمع‌آوری و مفید بودن معیارهای امتیازدهی استقبال می‌کنم.
>
> مخزن: [لینک]

## Technical walkthrough outline

1. The problem: high-volume public-channel feeds are noisy.
2. Collection boundary: public Telegram web pages, not private chats.
3. Analysis boundary: Gemini produces structured candidate fields; the application validates them.
4. Scoring: deterministic reader relevance, general importance, practical value, timeliness, credibility, and information density.
5. Safety: model output is untrusted; scores are not truth claims; runtime data and reader profiles stay local.
6. Current omissions: no outbound Telegram/Bale sender, hosted dashboard, or production scheduler in this public preview.
7. Ask: request reproducible feedback on parsing, setup, and ranking—not generic stars.

## Community-sharing checklist

- Read the target community's self-promotion rules first.
- Share one useful technical lesson or reproducible demo alongside the link.
- Disclose experimental status and the need for a Gemini API key.
- Never mass-DM users, repeat the same post across communities, buy engagement, or imply endorsement.
- Do not post until the repository is public and the release/tag points to the reviewed commit.
