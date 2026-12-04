# Public browser diagnostic spike — 2026-12-04 JST

**Historical evidence only:** this spike predates the profile split. For current execution conditions, exact Issue titles, and verification status, see [README — browser diagnostics](../README.md#ブラウザ診断登録済みプロフィール) and [Browser profile routing](browser-profile-routing.md). Do not use the old combined-run criteria as a current requirement.

## Current routing (summary)

The owner-only exact Issue titles select local-only (`[work-repo] browser-smoke`), example-only (`[work-repo] browser-probe example`), or Time-Ledger-only (`[work-repo] browser-probe time-ledger`). A main push changing the designated files runs local + example; main manual dispatch runs local only. The `browser-smoke-<run_id>` artifact retains the directories actually produced: `browser-output/` for local and `public-output/` for the selected public profile. For a successful public profile, expect its two viewport results; a local-only run need not contain public results. Confirm the relevant steps and actual artifact contents, not just the workflow conclusion. Retention is one day. Requests are restricted to fixed profiles and development verification of the shared tool.

## Original spike purpose
Validate the reusable work-repo diagnostic itself against two public test profiles, a static baseline (example.com) and the owner's publicly deployed Time-Ledger. This is a one-time capability test, not Time-Ledger's CI replacement. No source repository changes, authentication, private data, forms, or write operations.

## Design
- `tools/public_browser_probe.cjs` uses fixed HTTPS targets and independent fresh browser contexts for 1440×900 and 390×844 viewports. Captures viewport PNG, HTTP status, page title, language, description/canonical presence, robots, viewport metadata, H1 count, layout widths, horizontal overflow, browser errors and blocked request counts.
- Playwright pinned to 1.65.2 (official [release](https://github.com/microsoft/playwright/releases/tag/v1.65.2), published 2026-12-01 UTC); Ubuntu 24.04 retained. Context7 consulted for BrowserContext network routing, WebSocket routing and service-worker blocking.
- Only exact HTTPS origin and GET/HEAD are allowed by the request handler. `route.fetch({maxRedirects:0})` rejects redirects; other origins, downloads, WebSockets and service workers are blocked. Embedded policy assertions cover wrong scheme, port, lookalike origin, userinfo, POST and file URL. No issue text is evaluated or interpolated into commands.
- Important: browser interception is NOT OS-level network isolation, DNS rebinding protection, or a general SSRF defense. Playwright network routing can alter browser/network behavior; cross-origin resources and redirects intentionally unavailable. Do not generalize to arbitrary URLs, untrusted sites, production monitoring or a free CI proxy. Output may differ from ordinary browsers. No independent security review yet.
- At the time of this spike, `browser-smoke.yml` combined the local fixture and public profile tests; successful runs produced `browser-output/` and `public-output/`. The then-existing exact owner Issue title selected both tests. This combined behavior was subsequently superseded by the profile split; it is not the current Issue request contract.

## Evidence
- [Run 47215358658](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47215358658): success; all four public profiles returned HTTP 200. Local regression passed with Chromium 159.0.8154.6. Artifact 15778383121 (432194 bytes) downloaded and ZIP inspected; both Time-Ledger PNGs visually inspected in chat.
- [Run 47215148848](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47215148848): success; separate Issue #6 test of previous local-only workflow; Issue closed. The combined workflow's Issue path had not been separately run at that stage.

## Original spike completion criteria (historical)
- Local regression and all four public profile/viewport combinations complete.
- Inspect actual log results and screenshot artifacts; distinguish generation/download from image reading.
- Record failures accurately; do not present metadata checks as a Lighthouse audit or complete usability evaluation.
- The original spike left the split as a decision; [the later routing change](browser-profile-routing.md) implemented it. The independent security and policy review for any broader target support remains outstanding; use project-owned workflows or normal browsing for project-specific CI and routine site inspections.

Superpowers: brainstorming (bounded feasibility spike), verification-before-completion (evidence gate). No full TDD/independent review; policy checks are embedded assertions, not a demonstrated red-green cycle.

## Verified observations

| Profile | HTTP | Horizontal overflow | JS errors | Blocked requests | Request failures |
|---|---:|---|---:|---:|---:|
| example desktop/mobile | 200 | false / false | 0 | 0 | 0 |
| Time-Ledger desktop/mobile | 200 | false / false | 0 | 0 | 0 |

Time-Ledger title, ja language, description, canonical, robots index,follow, viewport metadata, H1 count 1 were present for both viewports. Desktop screenshot shows two-column input/result layout and version v0.1.5; mobile screenshot shows the vertically arranged input section. Only viewport capture, not full-page inspection or interaction testing. No blocked requests observed in this run; does not prove general isolation or ordinary-browser equivalence. The screenshot and JSON artifact expires after one day; durable evidence is this document and run log. No SEO ranking claim.

Status: the generic public profile capability and actual project constraint (capturing deployed page for visual inspection) were demonstrated. No broader security review or arbitrary target support. No ongoing CI monitoring of the external site.
