# Lighthouse fixture — 2026-12-04 JST

## Scope
Feasibility spike for a reusable audit tool. Fixed loopback HTML fixture with known good title and intentional missing image alt and button accessible name. No external target, user URL, project CI replacement, authenticated content, or arbitrary command. Use the runner's preinstalled Chrome and pin Lighthouse 13.7.0 (official release: https://github.com/GoogleChrome/lighthouse/releases/tag/v13.7.0). Context7 consulted for official CLI flags and output format.

## Execution and acceptance
- tools/lighthouse_smoke.cjs starts ephemeral loopback fixture, runs the CLI with a fixed argument array (no shell), collects JSON and HTML, validates four category scores and the three known audit outcomes, emits compact summary.
- .github/workflows/lighthouse-smoke.yml runs only on relevant main push, main manual dispatch or exact owner Issue title [work-repo] lighthouse-smoke. Case-sensitive event check before dependency installation. Read-only permissions, pinned actions, 6-minute job timeout, 1-day artifact retention.
- Pass requires successful job, valid scores, expected good/bad audit results, artifact listing and download. Distinguish artifact download from actual reading.
- Performance is a single synthetic lab measurement, not field Core Web Vitals, nor evidence of SEO rank. Local HTTP fixture scores are not production scores. HTML is only a generated report; no external page evaluation in this spike.
- Before broader adoption: dependency lockfile and security review; run project-specific audits in original project CI, not as a hosted free CI proxy. No full TDD or independent review for this feasibility spike.

Status: implemented; remote execution pending.
