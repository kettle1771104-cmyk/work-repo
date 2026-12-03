# Public browser diagnostic spike — 2026-12-04 JST

## Purpose
Validate the reusable work-repo diagnostic itself against two public test profiles, a static baseline (example.com) and the owner's publicly deployed Time-Ledger. This is a one-time capability test, not Time-Ledger's CI replacement. No source repository changes, authentication, private data, forms, or write operations.

## Design
- `tools/public_browser_probe.cjs` uses fixed HTTPS targets and independent fresh browser contexts for 1440×900 and 390×844 viewports. Captures viewport PNG, HTTP status, page title, language, description/canonical presence, robots, viewport metadata, H1 count, layout widths, horizontal overflow, browser errors and blocked request counts.
- Playwright pinned to 1.65.2 (official [release](https://github.com/microsoft/playwright/releases/tag/v1.65.2), published 2026-12-01 UTC); Ubuntu 24.04 retained. Context7 consulted for BrowserContext network routing, WebSocket routing and service-worker blocking.
- Only exact HTTPS origin and GET/HEAD are allowed by the request handler. `route.fetch({maxRedirects:0})` rejects redirects; other origins, downloads, WebSockets and service workers are blocked. Embedded policy assertions cover wrong scheme, port, lookalike origin, userinfo, POST and file URL. No issue text is evaluated or interpolated into commands.
- Important: browser interception is NOT OS-level network isolation, DNS rebinding protection, or a general SSRF defense. Playwright network routing can alter browser/network behavior; cross-origin resources and redirects intentionally unavailable. Do not generalize to arbitrary URLs, untrusted sites, production monitoring or a free CI proxy. Output may differ from ordinary browsers. No independent security review yet.
- Current workflow `browser-smoke.yml` includes local fixture and public profile test; on successful execution the artifact contains `browser-output/` and `public-output/`. Existing exact owner Issue title triggers both tests after this change. The workflow is a bounded development test, not a user-facing public arbitrary execution service.

## Evidence
- [Run 47215358658](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47215358658): launched from main push; results pending at time of writing.
- [Run 47215148848](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47215148848): separate Issue #6 test of previous local-only workflow; results pending at time of writing.

## Completion criteria
- Local regression and all four public profile/viewport combinations complete.
- Inspect actual log results and screenshot artifacts; distinguish generation/download from image reading.
- Record failures accurately; do not present metadata checks as a Lighthouse audit or complete usability evaluation.
- Decide whether local-only and public profile requests should be split before routine use. To generalize beyond fixed approved targets, design an independent security and policy review; use project-owned workflows or normal browsing for project-specific CI and routine site inspections.

Superpowers: brainstorming (bounded feasibility spike), verification-before-completion (evidence gate). No full TDD/independent review; policy checks are embedded assertions, not a demonstrated red-green cycle.
