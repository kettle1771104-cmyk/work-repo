# Browser smoke test — 2026-12-04 JST

## Goal
Verify that a standard GitHub-hosted runner can install Playwright, render a repository-owned local fixture, click a button, and return two PNG screenshots and a JSON result to ChatGPT. This is a feasibility spike, not a general URL runner or production-site test.

## Implementation
- `tools/browser_smoke.cjs`: binds a temporary loopback HTTP server, uses headless Chromium, checks HTTP status/title/initial and post-click status, captures before/after screenshots, closes browser and server.
- `.github/workflows/browser-smoke.yml`: owner-only exact Issue title `[work-repo] browser-smoke`; main push and manual dispatch also defined. Read-only token, pinned actions, timeout 8 minutes, artifact retention 1 day.
- Artifact `browser-smoke-<run_id>`: `before.png`, `after.png`, `result.json` on success. The workflow attempts upload even on test failure.
- No Issue body, arbitrary URL, shell command, credentials or outside project data accepted.

## Evidence and troubleshooting
- [First run 47214029088](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47214029088): failed before browser execution. npm install succeeded, but `ubuntu-latest` selected Ubuntu 26.04.1; Playwright 1.56.1 reported unsupported Chromium OS.
- Context7 lookup of official Playwright source/release notes confirmed that Ubuntu 26.04 support was added in 1.61. Source: https://github.com/microsoft/playwright/blob/main/docs/src/release-notes-js.md
- Changed only runner label to `ubuntu-24.04` to isolate cause. [Retest 47214147854](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47214147854): completed successfully. Job 144639052314 confirmed Chromium 141.0.7390.37, HTTP 200, PASS: button clicked, viewport 1000×600. Artifact 15778541847 (60,374 bytes) downloaded using GitHub connector. ZIP contained before.png, after.png and result.json; all read successfully. Both screenshots were visually inspected in the chat execution environment: the status changed from Ready to PASS: button clicked; image difference was confined to the status text.
- Playwright 1.56.1 is a fixed version used only for this local fixture experiment, not a recommendation to use an old browser on untrusted public pages. Evaluate an up-to-date, explicitly pinned version before broader usage.

## Acceptance checks
1. PASS — installation and browser job successful.
2. PASS — logs and result JSON confirm HTTP 200 and PASS: button clicked.
3. PASS — downloaded artifact via GitHub connector, inspected known ZIP entries, and visually inspected both PNGs.
4. PASS — owner Issue #6 triggered [run 47215148848](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47215148848) with exact issue correlation; local browser test and upload succeeded. This run tested the previous local-only workflow before public profiles were added.
5. README distinguishes the verified local-only run from the newer public-profile test.

## AI tooling
Context7: queried official Playwright API/CI and OS requirements. Superpowers: read brainstorming, writing-plans, TDD, verification-before-completion and systematic-debugging guidance; used evidence-based failure diagnosis. This bounded spike did not implement a full TDD/red-green workflow or independent review. AGENTS.md records optional use of both tools; neither is a runtime dependency.

## Offline state synchronization fixture (#10, #11, #35)

The fixed browser state fixture (`node tools/browser_state_fixture.cjs`) runs only in existing local/regression modes. It uses inline synthetic HTML with all requests blocked; no arbitrary URL/input. Both PC/mobile state transitions and a deliberately stale recommendation panel are checked against explicit expected IDs. See [UX evidence](ux-review.md). Screenshot output is under browser-output/state/; generated images do not themselves establish visual review. Local Chromium smoke and three image inspections completed; existing pinned Playwright runner executes this new step on a later eligible main push/local owner request. Live dependency acquisition is not tested here.
