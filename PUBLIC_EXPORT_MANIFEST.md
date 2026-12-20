# Public export manifest

Source reviewed: `danial-marzban-work/lifeos-agent`, `main`, commit `ae870e02436ac4f1ae4f6d2712ff07450704dd89`.

## Excluded
- All `data/**` runtime records and delivery state.
- Owner-specific `profile.json` and `profile.md`.
- Generated `docs/index.html`.
- Original Git history and delivery-state branch.
- All production scheduled and real-send workflows.
- Real channel lists and real-content fixtures.

## Included after sanitization
- Core collector, analysis, policy, selection, message formatting, runtime guard, and local JSON state helpers.
- Maintenance helper needed by the collector.
- Synthetic safety tests, neutral profile template, dependency declarations, and offline CI only.

This manifest describes the intended export. It is not a claim that every possible privacy or security issue has been eliminated.
