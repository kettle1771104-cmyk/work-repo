# Browser profile routing — 2026-12-04 JST

Purpose: split local regression and explicit fixed public profile runs. Keep the owner-only request mechanism, avoid repeated access to unrelated sites, and reject unknown or malformed input before browser installation. This is a small incremental design, not an arbitrary URL service.

- `tools/browser_policy.cjs`: strict profile map and event selector. Issue action must be opened, both numeric IDs must match, title is case-sensitive. GitHub expression comparisons are case-insensitive, so a second exact check reads the trusted event file and emits only a fixed mode to GITHUB_OUTPUT.
- `tools/public_browser_probe.cjs`: accepts exactly one fixed profile ID; unknown or missing input exits nonzero before loading Playwright.
- `tests/browser_policy.test.cjs`: five behavioral tests, including wrong IDs, lookalike profile IDs, arbitrary URL, shell-like input, non-main refs, edited event and incorrect case.
- Workflow: local-only Issue, explicit example/Time-Ledger Issue; main push runs local fixture plus example only; manual dispatch local only. No project CI proxy. No changes to other repositories.
- Scope: application request allowlist, not an independent security review or complete network sandbox. Existing restrictions in public-browser-probe.md apply.
- Local verification: Node v22.16.0, test-first baseline adapted from previous all-target behavior, 5 failures; minimal policy implementation 5/5 passed. Baseline was a local extracted model of the prior behavior, not a failing remote CI run. The opened-event fixture was refined during the cycle.
- Remote verification: pending. Verify push regression and one exact example Issue; then verify wrong-case title cannot install or run Chromium. Record run IDs and outcomes before calling the change complete.

No new dependency, no new branch, no extra public targets.
