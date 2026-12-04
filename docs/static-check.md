# Static HTML and JSON contract check (#10)

Read-only local Python 3.10+ check of trusted stable saved files, in the target project. No browser, network, generator execution, files written or production data on work-repo.

`python tools/static_check.py page.html records.json --version v1`

Opt-in contract: one lexical meta name="build-version" with expected content, and a UTF-8 JSON object with exactly version and records keys, e.g. {"version":"v1","records":[{"id":"a"},{"id":"b"}]}. Record IDs and version are explicit case-sensitive ASCII tokens (letters, digits, underscore, dot, colon, hyphen; 1–256 chars). Record objects may have additional fields; their values are not validated. The expected version comes independently from the reviewed build contract. Up to 8 MiB per input, 50,000 records; reject invalid UTF-8, duplicate JSON keys, nonstandard JSON constants and invalid shape/IDs.

Check lexical HTML id uniqueness; same-document simple fragment links and label for / aria-labelledby / aria-describedby / aria-controls targets. Empty fragment is ignored, top/encoded/complex fragments request review, duplicate attributes, unsupported IDs, base and template/noscript/svg/math contexts request review. The latter contexts are skipped; ambiguity can suppress missing-target checks, so review is never a pass. One lexical version marker is required. This is a deliberately limited HTMLParser-based check, not HTML5 conformance or actual DOM inspection, nor a check of accessible name, visibility or labelability. The version and uniqueness checks do not prove that the record IDs match the displayed data. Dynamic DOM and cross-panel state consistency require browser tests. JSON extra fields are not schema validated or numerically compared. No claim of sanitization or semantic correctness.

Exit 0 pass, 1 fail/review, 2 invalid input; bounded finding codes/counts only, no field values. Use generation-check for expected committed bytes and delivery-check for saved live response identity. Existing richer project schema validators take precedence.

Local tests: 9 tests, 9 expected assertion failures across subtests against empty-result stub, then 9/9 passed. Includes duplicate IDs, missing target, version mismatch, invalid record/JSON, ambiguous contexts and bounded receipt. CI to be checked; no live DOM or real-site data tested.

## Literal text regression (#49)
Title/textarea and raw-text contents are not counted as markup. Plaintext or ambiguous self-closing text elements require review or failure, not pass. Ordinary title and textarea text remain supported. No full DOM parsing is claimed.
