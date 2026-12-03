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
- Changed only runner label to `ubuntu-24.04` to isolate cause. [Retest 47214147854](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47214147854): dependency install in progress at last check. Do not consider PNG generation/reading verified until run and artifact inspection succeed.
- Playwright 1.56.1 is a fixed version used only for this local fixture experiment, not a recommendation to use an old browser on untrusted public pages. Evaluate an up-to-date, explicitly pinned version before broader usage.

## Acceptance checks
1. Installation and browser job successful.
2. Logs and result JSON confirm HTTP 200 and PASS: button clicked.
3. Download artifact via GitHub connector, safely inspect known ZIP entries, and visually inspect both PNGs in chat execution environment.
4. Confirm owner-only Issue trigger and record exact run ID.
5. Only then advertise browser test as verified in README.

## AI tooling
Context7: queried official Playwright API/CI and OS requirements. Superpowers: read brainstorming, writing-plans, TDD, verification-before-completion and systematic-debugging guidance; used evidence-based failure diagnosis. This bounded spike did not implement a full TDD/red-green workflow or independent review. AGENTS.md records optional use of both tools; neither is a runtime dependency.
