# CI receipt comparison (#10, #11)

Read-only offline comparator, Python 3.10+, no network or GitHub writes. Use after reading the intended repository's run, exact attempt's jobs/steps and checkout/test logs. Do not treat an API success response, a successful workflow whose required step was skipped, or a previous head's success as validation. The caller must independently establish the intended repository, reviewed head, exact run/attempt, expected checked-out SHA and required job/steps; never derive all expectations from the same observed receipt.

`python tools/ci_receipt.py expected.json observed.json`

Both inputs are normalized JSON objects (not raw API responses). Synthetic example: expected:

```json
{"repository":"example/project","run_id":42,"run_attempt":2,"head_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","checked_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","job_name":"verify","required_steps":["build","test"]}
```

Observed:

```json
{"repository":"example/project","run_id":42,"run_attempt":2,"head_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","checked_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","run_status":"completed","run_conclusion":"success","job_id":99,"job_run_id":42,"job_run_attempt":2,"job_name":"verify","job_status":"completed","job_conclusion":"success","steps":[{"name":"build","status":"completed","conclusion":"success"},{"name":"test","status":"completed","conclusion":"success"}]}
```

Use the exact named job/step identifiers from trusted workflow definition, not fuzzy matches; unique names required. Obtain job metadata from the intended run attempt, not the latest attempt blindly. Record checkout identity immediately before validation from actual checkout evidence (e.g. git rev-parse HEAD in the validation job). PR head and tested merge SHA can legitimately differ; specify both expected values independently. If checkout evidence is missing, use null, not a guessed SHA. This comparator handles a single required job; independently check every required job. If the intended job has not been created or its metadata cannot be obtained, use null for all six job fields (job_id, job_run_id, job_run_attempt, job_name, job_status, job_conclusion), null checked_sha and empty steps. Partial job identity is invalid. Keep the independently observed run identity and status; never fabricate IDs. A pending or successful run without job evidence is incomplete, while a terminal non-success run fails the promotion gate even without jobs. In particular action_required adds run_action_required (or job_action_required) in addition to the existing failure code; this does not prove a test executed or failed. Unknown statuses or malformed receipts are input errors. A successful step with continue-on-error or misleading script output is not proof that an underlying test passed; review workflow and logs. No API authentication, cryptographic provenance, actual test execution or deployment proof.

Each input <=64 KiB, exact keys, strict UTF-8 JSON, duplicate keys and nonstandard constants rejected. IDs positive integers, full lowercase SHA-1 hex, 1–64 required step names, <=128 observed steps. Results: pass (0), fail/incomplete (1), invalid input (2). A known mismatch or non-success terminal required run/job/step takes priority over missing/pending evidence. Output is status and fixed reason codes (required-step positions zero-based); no source data.

## Handoff

Retain privately the independent expectation, observed run/job/log identity, and the reviewed final head. Re-read the current branch before promoting; if it moved, obtain new evidence. For artifacts, separately record run/attempt/job, artifact ID/name/expiry, independent expected size/hash manifest, download result and actual byte verification using [artifact verifier](artifact-verify.md). Never infer file availability from artifact listing; skipped jobs, incomplete logs, expired or inaccessible artifacts are not success. For research and UI results distinguish source retrieval, content/visual inspection and human usefulness. No remote actions are triggered by this tool.

Local synthetic test-first verification: 12 tests, red against stub (19 assertion failures including subtests), green all 12 on Python 3.13.5. No production CI receipt normalized or independently verified by this tool yet. Full repository regression pending PR CI. No new external workflow.

## Pipeline failure and delivery handoff (#10)

For Linux Bash run steps, use explicit `shell: bash` or `defaults.run.shell: bash` (GitHub uses bash --noprofile --norc -eo pipefail); do not rely on the unspecified default bash -e for a pipeline with tee. For shell scripts invoked separately, set/check pipefail inside the relevant shell or preserve the actual test exit status. A success marker alone is not sufficient; inspect exit status and required tests. Never mask a mandatory failure with continue-on-error, an unconditional promotion step or || true. Diagnostic upload may run after failure, but promotion must not.

Local synthetic reproduction on 2026-12-04: intentional Python AssertionError piped through tee with bash -e returned 0 and created a local promotion marker; explicit -eo pipefail returned 1 and did not create it. Added two fixed local tests (failing/positive control, both passed). Tests exercise Bash locally, not the target project's actual workflow. This repository's Linux index workflow now specifies bash explicitly. Official reference: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax .

Separate source CI and hosting deployment. Record intended SHA, actual checkout SHA, hosting build/deploy identity, queued/running/failed/skipped/ready status, and independent expected versus actual public asset hashes with observation time. A ready later deployment is not proof an earlier failed one succeeded; CI success does not establish current public content. Recheck only after the intended version is ready, using bounded retry; stop on wrong version or unknown state. Do not force a redeploy or change settings solely to obtain green evidence. Use delivery-check for saved responses; private host IDs/credentials remain private.

## Reported zero-job approval gate (#10, #11)

An anonymized [field report in #10](https://github.com/kettle1771104-cmyk/work-repo/issues/10) describes bot-generated candidate commits followed by action_required with zero jobs, then normal CI starting after an independently necessary owner-authorized regression-test registration commit. The report does not establish that all bot events behave this way or that the later main CI finished. Distinguish approval-required from executed failure, confirm repository/run/attempt/head and actual job evidence, and use the repository's approved approval or legitimate subsequent change path only. No empty-commit retry loop, permission broadening or approval circumvention. A fail verdict blocks promotion, not a claim that a test ran.

## Partial verification when the connector cannot read CI (#10)

If the intended PR run or logs are unavailable, retain the original unresolved CI status. When authorized, retrieve only the needed source, tests, dependency declarations and fixtures at the exact candidate revision into an isolated local environment. Compare raw blob IDs against independently retrieved commit/tree metadata (e.g. git hash-object --no-filters on raw file bytes for a SHA-1 repository); do not infer byte identity from a text-rendered API response, and stop on mismatch. Use the project's actual declared dependencies and trusted synthetic inputs; do not bypass network or sandbox restrictions. Record which files/versions, test commands and dependency substitutions or omissions were used, actual exit status, and what was not exercised. If full-repository CI is required for promotion, partial success cannot replace it. Use approved full CI later when available; do not generate an invented CI receipt. Keep private code/data in the originating authorized environment.

A [reported field case in #10](https://github.com/kettle1771104-cmyk/work-repo/issues/10#issuecomment-7426751325) used connector blob SHA comparison and isolated partial tests including a previous-version equality comparison while PR Actions could not be confirmed. This is a reported fallback route, not full CI or a newly reproduced work-repo test. Run 47444190472 verified 220/220 tests for #53's no-job receipt change; that work-repo CI is distinct from the originating project's reported tests.
