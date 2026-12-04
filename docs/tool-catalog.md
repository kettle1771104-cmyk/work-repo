# work-repo tool catalog (pilot)
Prefer native tools and the project's approved environment. Consult this index only for unresolved development diagnostics or verification. Selection is not authorization to execute.

| ID | Use / boundary | Environment; evidence | Guide |
|---|---|---|---|
| network | DNS/TCP/TLS/HTTP; not global availability | Python; fixed fixture verified | docs/network-probe.md |
| browser | JS/UI/screenshots; not arbitrary URL | Playwright; fixed fixtures verified | docs/browser-profile-routing.md |
| lighthouse | Lab audit; not indexing/ranking | Node/Chrome; local fixture verified | docs/lighthouse-smoke.md |
| lighthouse-summary | Existing audit JSON; no browser | Node local; verified | docs/lighthouse-smoke.md |
| artifact | ZIP inventory and independent manifest SHA-256; no extraction | Python local; ~1 MiB round trip verified | docs/artifact-verify.md |
| sitemap | Saved XML/text sitemap and robots declaration; not crawl/index status | Python local; fixture verified | docs/sitemap-check.md |
| assets | Build HTML references and explicit model weightsManifest; not HTTP/runtime | Python local; fixture verified | docs/asset-check.md |
| permission | Synthetic CLI read/write/git/test and direct TCP receipt comparison; not a security proof | Python/Git local; fixture verified; actual CLI sandbox unverified | docs/permission-probe.md |
| task-status | Windows scheduled task registration/run receipt; not application success | Windows PowerShell; mock fixture verified | docs/task-check.md |
| resume-fixture | Transactional synthetic checkpoint/retry; not real job resumption | Python/SQLite local; fixture verified | docs/resume-fixture.md |
| input-check | Saved flat CSV/JSON contract, date range, key coverage; not acquisition/computation | Python local; fixture verified | docs/input-check.md |
| claude-cli | Windows Claude Code missing/shadowed CLI, launch/auth preflight; no install automation | Windows; adoption report, guide only | docs/windows-claude-cli.md |
| repo-index | Entry document byte budgets and explicit task references; not token measurement | Python local; fixture verified | docs/repo-index-layout.md |
| json-guard | Bounded JSON record extraction and guarded single-string-field candidate; no remote update | Python local; fixture verified | docs/json-guard.md |
| ci-receipt | Saved run/job/required-step and checked SHA comparison; not provenance proof | Python local; fixture verified | docs/ci-receipt.md |
| generation-check | Committed generated blob hashes and allowed changed paths; not a generator | Python/Git local; fixture verified | docs/generation-check.md |
| delivery-check | Saved response/body identity, static SEO markers, simple saved robots prefix rules | Python local; fixture verified | docs/delivery-check.md |
| static-check | Saved HTML IDs/references and explicit JSON record/version contract; not DOM | Python local; fixture verified | docs/static-check.md |
| evidence-check | Saved claim source/state/form and separate task outcomes; not factual verification | Python local; fixture verified | docs/evidence-check.md |
| cli | CLI compatibility; not arbitrary commands | Ubuntu fixture; FFmpeg absent, partial | docs/cli-smoke.md |

Read access suffices for discovery. Before acting, read AGENTS.md and the selected guide. Owner-only fixed Issue operations are for work-repo tool development, not other-project CI. No secrets, private data, policy bypass or arbitrary remote execution. Actual crawler access, full robots rule evaluation, live asset dependency tracing, live Windows task behavior and actual CLI network policy verification: not implemented. If unavailable, report the gap; do not guess.
