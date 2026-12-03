# Lighthouse fixture — 2026-12-04 JST

## Scope
Feasibility spike for a reusable audit tool. Fixed loopback HTML fixture with known good title and intentional missing image alt and button accessible name. No external target, user URL, project CI replacement, authenticated content, or arbitrary command. Use the runner's preinstalled Chrome and pin Lighthouse 13.7.0 (official release: https://github.com/GoogleChrome/lighthouse/releases/tag/v13.7.0). Context7 consulted for official CLI flags and output format.

## Execution and acceptance
- tools/lighthouse_smoke.cjs starts ephemeral loopback fixture, runs the CLI with a fixed argument array (no shell), collects JSON and HTML, validates four category scores and the three known audit outcomes, emits compact summary.
- .github/workflows/lighthouse-smoke.yml runs only on relevant main push, main manual dispatch or exact owner Issue title [work-repo] lighthouse-smoke. Case-sensitive event check before dependency installation. Read-only permissions, pinned actions, 6-minute job timeout, 1-day artifact retention.
- Pass requires successful job, valid scores, expected good/bad audit results, artifact listing and download. Distinguish artifact download from actual reading.
- Performance is a single synthetic lab measurement, not field Core Web Vitals, nor evidence of SEO rank. Local HTTP fixture scores are not production scores. HTML is only a generated report; no external page evaluation in this spike.
- Before broader adoption: dependency lockfile and security review; run project-specific audits in original project CI, not as a hosted free CI proxy. No full TDD or independent review for this feasibility spike.

Status: fixed local audit verified. [Run 47218145561](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47218145561) succeeded with Lighthouse 13.7.0, Chrome 158.0.8127.88, mobile, scores performance 100 / accessibility 75 / best-practices 96 / SEO 92. Known title passed; missing alt and unlabeled button both failed as expected. Artifact 15780820374 downloaded; JSON inspected, HTML present but not visually rendered.

## Compact report v1

- tools/lighthouse_summary.cjs exports summarize and supports a local CLI; no new dependencies, no network access. Standard categories only; scores 0–100 or null, referenced subperfect scored audit IDs deduplicated, errors and missing audits separate, other unscored modes counted; selected metrics preserve numeric units. Arbitrary raw details, requested URLs and warning text omitted. This is not anonymization or a substitute for the full report. Input size bound 50 MiB in CLI; not a public upload service.
- Tests: local Node 22.16.0, five behavior tests fail against empty stub and all pass against implementation. Actual downloaded fixture JSON 316613 bytes → compact JSON 1424 bytes (99.55% smaller, not measured tokens), five issue IDs, zero audit errors or missing refs. Context7 official LHR format consulted. No new package installation for summarization.
- CI now runs both existing policy tests and summary tests, generates compact.json, verifies known issues and matching category scores, then uploads report. Remote regression [47219409831](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47219409831) succeeded: 10/10 tests, compact.json generated and compared against original category scores, known issues detected, 318507 → 1557 bytes; artifact 15781920108 uploaded. This run's performance score was 98, illustrating lab variability. No independent review. Project-specific CI belongs in its own repository.
