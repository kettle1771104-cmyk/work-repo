# Synthetic interruption/recovery fixture (#13, related #11)

Purpose: a small, fixed two-step synthetic job demonstrates durable checkpoints and safe retry. Python standard library SQLite only; no external commands, AI invocation, network, task scheduling or quota inference. Use a new dedicated database in a trusted disposable directory, never an existing application database. The supplied target SHA is a caller-verified identity, not a Git HEAD inspection. Keep actual project identities and receipts private.

Example (synthetic IDs, use the same IDs and database for retry):
```sh
python tools/resume_fixture.py fixture.db --run-id aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa --sha bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb --simulate interrupt
python tools/resume_fixture.py fixture.db --run-id aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa --sha bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
```
First result: interrupted, prepare committed, verify next. Second: completed, only verify executed. Third: already_completed, no step executed. Use --simulate error for a controlled exception before verify commits. Never kill actual work.

Checkpoint and synthetic result are committed in one SQLite transaction. BEGIN IMMEDIATE serializes writers; a competing writer after two seconds or any other database error yields storage_error and no retry authorization. Receipt values and exact ordered prefix are validated. Wrong run ID/SHA yields identity_mismatch; invalid receipt yields invalid_checkpoint. No automatic deletion, repair or reset. CLI exit 0 completed/already_completed, 1 other statuses, 2 invalid arguments. JSON distinguishes committed steps, steps executed by this invocation and next candidate step. On storage_error, prior lists are last observations only; reacquire trusted state before any action.

General handoff contract for #11: preserve task/run identity, independently check actual target SHA and input hashes, re-read existing evidence, verify no live conflicting operation, classify completion/error/uncertainty, and resume only an independently verified idempotent or transactional step. A real external side effect and checkpoint cannot be assumed atomic; use application-specific idempotency/reconciliation, not this fixture as a production runner. Report unknown when evidence is missing. No scheduler modifications or permission bypass.

Verification: local Python 3.13.5, eight tests failed against a placeholder then eight passed; two additional boundary tests (invalid receipt and held writer lock) passed, total 10/10. Interruption is a controlled KeyboardInterrupt before commit, not OS crash/power-loss evidence. Storage failure uses a directory at the database path and an actual SQLite writer lock, not an OS ACL denial test. Windows and actual CLI/scheduler integration remain unverified. PR #20 merged (716c87c7942122118f30acc9699602cd73675cdf); CI [47230849147](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47230849147), job 144697228528: 60/60 Python regression tests and index consistency passed.
