# #13: integration and validation handoff

Status: minimum reusable implementations merged; real target-environment acceptance remains open. This is not a new runner or an instruction to relax existing permissions.

## Evidence

| Capability | Guide | Evidence | Remaining acceptance |
|---|---|---|---|
| Filesystem / CLI permissions and read-only profile | [permission probe](permission-probe.md) | [PR #22](https://github.com/kettle1771104-cmyk/work-repo/pull/22), [68-test CI](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47232325100) | actual CLI launch method, OS ACLs, intended policy and negative controls |
| Direct TCP permission receipts | [permission probe](permission-probe.md#direct-tcp-receipt-comparison-optional-13) | [PR #23](https://github.com/kettle1771104-cmyk/work-repo/pull/23), [85-test CI](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47234444838) | actual approved direct route; unknown evidence remains unknown |
| Task Scheduler read-only status | [task check](task-check.md) | [19 Windows fixture assertions](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47229893218) | target task query, identity/trigger expectations and independent application receipt |
| Synthetic interruption and resume | [resume fixture](resume-fixture.md) | [PR #20](https://github.com/kettle1771104-cmyk/work-repo/pull/20), [60-test CI](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47230849147) | actual project-specific idempotency and independently verified checkpoint; not a production runner |
| Saved CSV/JSON input contract | [input check](input-check.md) | [PR #26](https://github.com/kettle1771104-cmyk/work-repo/pull/26), [103-test CI](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47235952014) | independent source-specific contract and expected coverage, computation verification |

Main integration commit `36e4708af2a9e28048f73e63d3c16d92f0a4c6f2`: [CI 47236699884](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47236699884) completed successfully, job 144717611113, 103/103 Python tests and generated Skill index check (3437 UTF-8 bytes). These are fixture results, not evidence of a user's actual task, actual sandbox, real data or application success.

## Adoption sequence (target project / owner's machine only)

1. Select only the checks relevant to the problem. Review AGENTS.md and the linked tool guide at a verified revision. Use the approved local project environment and stable disposable synthetic fixtures. Keep original security settings and authentication unchanged. Never put restricted inputs, task definitions, personal identifiers, or private receipts in public work-repo.
2. For a changed CLI version/launch route, prepare the permission fixture in an authorized baseline context. Record version, route and intended profile privately; collect baseline and actual separately. Stop if authorization is absent. Treat blocked or unverifiable operations as not_checked, not as protection success. Clean up only the dedicated synthetic files.
3. Only if direct testing is already permitted, compare approved fixed TCP receipts with the expected policy selected in advance. Do not bypass a proxy, seek elevation, or test additional destinations. Otherwise leave network permission unknown.
4. For an existing task, compare the intended task definition and optional UTC start window with the read-only scheduler result. Obtain an independent application completion receipt for the same run; a previous success, task registration, or zero result alone is insufficient. No schedule mutation.
5. For an interrupted job, re-read task/run identity, actual target commit, input hashes and current checkpoint. Exclude concurrent work. Reconcile any external side effects before retrying; resume only an independently verified safe step. Never reuse the synthetic SQLite fixture as an application checkpoint.
6. Validate saved input against an independently fixed contract and expected key coverage. Preserve acquisition, validation and computation statuses separately; stop downstream on incomplete/invalid. Retain original evidence on retry.

## Private handoff record (template, not a new required schema)

Record tool revision, fixture/run identity, launch context, expected policy or contract, actual result, evidence reference, limits and next safe action. Keep evidence where it is authorized. Public issue comments should contain only anonymized reusable findings, not raw receipts. Use existing #10/#11 evidence workflows for broader run/artifact identity. If real validation is not possible, record the specific unknown and stop; do not generate more synthetic tools to hide the gap.

No live owner task, CLI ACL/network denial, power-loss recovery or restricted data was tested in this handoff. Do not close #13 as fully validated until adoption evidence or an explicit scope decision is recorded. Further work should address actual observed failures, rather than expanding the fixture into a generic automation platform.
