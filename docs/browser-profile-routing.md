# Browser profile routing — 2026-12-04 JST

For task-based visual/UI review, see [UI/UX design and review guide](ux-review.md). Browser diagnostics alone do not establish usability.

Purpose: split local regression and explicit fixed public profile runs. Keep the owner-only request mechanism, avoid repeated access to unrelated sites, and reject unknown or malformed input before browser installation. This is a small incremental design, not an arbitrary URL service.

- `tools/browser_policy.cjs`: strict profile map and event selector. Issue action must be opened, both numeric IDs must match, title is case-sensitive. GitHub expression comparisons are case-insensitive, so a second exact check reads the trusted event file and emits only a fixed mode to GITHUB_OUTPUT.
- `tools/public_browser_probe.cjs`: accepts exactly one fixed profile ID; unknown or missing input exits nonzero before loading Playwright.
- `tests/browser_policy.test.cjs`: five behavioral tests, including wrong IDs, lookalike profile IDs, arbitrary URL, shell-like input, non-main refs, edited event and incorrect case.
- Workflow: local-only Issue, explicit example/Time-Ledger Issue; main push runs local fixture plus example only; manual dispatch local only. No project CI proxy. No changes to other repositories.
- Scope: application request allowlist, not an independent security review or complete network sandbox. Existing restrictions in public-browser-probe.md apply.
- Local verification: Node v22.16.0, test-first baseline adapted from previous all-target behavior, 5 failures; minimal policy implementation 5/5 passed. Baseline was a local extracted model of the prior behavior, not a failing remote CI run. The opened-event fixture was refined during the cycle.
- Remote verification: [Issue #7 run 47217493177](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47217493177) passed all five tests and executed only the example profile. Both viewports returned HTTP 200. Artifact 15777369533 (147605 bytes) was downloaded and ZIP entries, result JSON, PNG signatures and dimensions were checked: exactly two example results (1440×900, 390×844), no local or Time-Ledger outputs. The PNG contents were not visually reviewed in this cycle.
- Negative [Issue #8 run 47217499197](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47217499197): wrong-case title reached the strict policy check; mode none; tests, browser install, browser execution, and upload all skipped; no artifacts. Workflow conclusion success denotes safe rejection, not a successful browser diagnostic.
- [Push regression run 47217463036](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47217463036): completed successfully; all five policy tests, Playwright installation, local fixture and example profile passed; Time-Ledger skipped; artifact upload succeeded.

No new dependency, no new branch, no extra public targets.

## Own-repository PR fixture verification (#12)

To verify a new local-only browser fixture before merging, allow the existing workflow's pull_request event for relevant fixture/policy files targeting main, only when both the PR author and event sender are the authenticated owner and both head/base repositories are exactly work-repo. A second strict event-file check verifies action, numeric IDs, PR number and matching merge ref; mode is local only. No pull_request_target, forks, write token, secrets, public profiles, arbitrary URL or Issue body input. This adds an explicitly bounded own-repository development CI trigger, not another-project runner. Existing main/owner Issue rules are unchanged. Local policy red-green: owner PR test failed before adding the route; both new policy tests passed afterward including non-owner/fork/wrong-ref rejection. GitHub-hosted execution pending.
