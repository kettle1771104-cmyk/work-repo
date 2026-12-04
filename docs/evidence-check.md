# Research evidence and task outcomes (#11)

A minimal local normalized receipt comparator, Python 3.10+. No source retrieval, content interpretation, or browsing; never authenticates evidence or determines truth. Use for one claim and one predeclared representative task, not an automatic research platform. Keep actual source URLs, versions, route, HTTP status, artifact references/hashes, DOM/images, claim text and reasoning in the authorized project's private record; the compact receipt uses opaque IDs. Prefer existing source-management and test tools when sufficient.

`python tools/evidence_check.py expected.json observed.json`

Expected (independently specified before reviewing):
```json
{"kind":"observation","version":"v2","state":"stage-2","forms":["dom","screenshot"],"min_groups":1}
```

Observed (synthetic example, not actual evidence):
```json
{"sources":[{"id":"a","group":"source-1","form":"dom","retrieval":"ok","version":"v2","state":"stage-2","review":"confirmed","captured_utc":"2026-12-04T12:00:00Z"},{"id":"b","group":"source-1","form":"screenshot","retrieval":"ok","version":"v2","state":"stage-2","review":"confirmed","captured_utc":"2026-12-04T12:00:01Z"}],"task":{"reach":"pass","content":"pass","citation":"pass","human":"not_checked","actions":2,"scrolls":1,"mechanical_ms":300,"reading_ms":null}}
```

Kinds specification/observation/inference remain distinct. Version is a required expected token; state null means no comparison, not observed state match. All supplied sources are linked to this claim; source form is excerpt/text/dom/screenshot/metadata/measurement. Retrieval ok/failed/not_checked, actual version/state may be null if unknown, review confirmed/contradicted/not_checked, timestamp exact UTC seconds or null. Record actual acquisition route and status separately; do not label snippets as full text, successful HTTP as rendered DOM, generated screenshot as reviewed image, or default state as a failed transition's target. Source groups are explicitly assigned by the reviewer; same-origin/copied/syndicated evidence should not be counted as independent merely because it uses another retrieval route. Group count checks supplied labels, not actual independence. Review confirmed means a reviewer examined evidence and linked it to the claim; the checker cannot verify that assertion.

Claim complete requires every linked receipt to be eligible (successful retrieval, requested version/state matched, capture time and confirmed review), the required forms and minimum number of groups represented. A known version/state mismatch or contradiction produces fail; missing evidence produces incomplete. Required forms are not interchangeable. Task reach/content/citation are separately assessed against predeclared task criteria, including held-out conditions and negative examples; failure has priority over not_checked. Human outcome is separate, never derived from machine success. Counts and durations are nonnegative integer or null. Mechanical elapsed milliseconds, intentional actions and explicit scrolls are distinct; reading_ms may only be recorded when human evaluation was performed. Do not treat automated timing as actual reading time.

Exact fields, <=64 KiB each input, <=32 source receipts, unique source IDs/required forms, simple ASCII tokens <=128 characters, UTC calendar dates validated. Output includes fixed reason codes/counts, not source IDs/values. Exit 0 means claim metadata complete and machine task outcomes pass, 1 incomplete/fail, 2 invalid input. The human field (including fail) is deliberately NOT part of exit 0; human usefulness/quality gates must independently check it. No content correctness, source truth, independence, security, or real user success is proven by this tool.

## Evidence and limitations

Local test-first: 10 tests with 12 expected assertion failures against the stub, all 10 passed after implementation. Tests distinguish a search excerpt from DOM, wrong/default version/state, missing review/time, failed retrieval, source-group count, task reach vs content, malformed timestamp/duplicate ID and machine time vs reading time. No real external source, production task or human evaluator tested. Full regression pending PR CI. Avoid public logging of real project data.
