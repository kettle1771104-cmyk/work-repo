# Bounded JSON extraction and guarded candidate (#10, #33)

When an authorized project's large JSON cannot be transmitted or updated as a whole through a connector, prefer existing structured retrieval and local tools. A reported ~2.9-million-character transfer failed with an HTTP/2 error; the precise cause and size threshold remain unknown. This tool is a limited local fallback, not a connector transport repair or remote patch API.

## Scope

Python 3.10+ standard library. Trusted stable local files only, in the target project's authorized environment. No network, GitHub writes, workflow generation, arbitrary expressions, credentials or code execution. Input must be UTF-8 JSON without BOM, with a top-level object keyed by ID and object-valued records for selected IDs. Duplicate JSON keys, nonstandard constants and negative-zero numeric tokens (including integer, decimal and exponent forms) anywhere in the input are rejected. Ordinary zero, nonzero negative numbers and strings containing '-0' remain supported. Rejecting negative zero before conversion prevents loss of its sign in both selection and candidate generation; this is not a guarantee of lexical numeric representation preservation. Existing project formats that do not fit this shape should use their own reviewed transformation. Never move private data to public work-repo or run another project's CI here.

### Select only what is needed

`python tools/json_guard.py select data.json --id example --field name --field count --max-output-bytes 8192`

Returns selected fields and source SHA-256. One ID, 1–16 distinct fields, names/IDs at most 256 characters. The complete successful stdout JSON including newline must fit the requested byte limit (256–65536, default 8192). Oversize results are rejected rather than silently truncated. Nested values are returned only if explicitly selected and the output fits; this is not recursive search, a streaming parser or a redaction guarantee. Selected values may contain sensitive content: check authorization before use. Input limit 8 MiB, parsed locally, not a statement about a connector limit.

### Generate a candidate with an explicit guard

Prepare a small local request JSON (substitute independently obtained source SHA-256):

```json
{"expected_sha256":"<actual SHA-256>","id":"example","field":"name","old":"old text","new":"new text"}
```

`python tools/json_guard.py candidate data.json --request request.json --output candidate.json`

The exact source hash, record ID, existing field and expected old string must match. Only one existing string field can change; no insert/delete, multi-operation patch or arbitrary executable input. Request cap 64 KiB, input and effective candidate cap 8 MiB. A no-op, stale source, missing field or unsupported value fails. It compares the whole parsed candidate with the intended change using Decimal parsing for fractional values; numeric changes caused by serialization fail closed. It rewrites JSON formatting (not a byte-preserving edit). The receipt has hashes, candidate size and changed-field count, not record values. Candidate output must not already exist, even if it equals the source path. Original input is not modified. If a write fails, discard any partial candidate in the authorized environment; success is not reported. This is not atomic replacement, fsync durability, a hostile-filesystem security boundary, or concurrent-update protection for subsequent promotion.

## Handoff / promotion

Before changing a real repository, independently compare current branch/head and source blob/file hash with the reviewed source, validate the candidate's hash, run the project's existing generator/tests and inspect the semantic diff. Keep the reviewed patch request and concise receipt privately. Reject stale source or unexpected changes. Apply only in the project's authorized isolated branch using its normal reviewed process. After an uncertain transport failure, re-read target branch and blob identity before retrying; never assume failure means no write. Avoid temporary write-enabled workflows where normal local tooling suffices; do not create remote execution infrastructure here.

Exit 0 success, nonzero input/output/validation failure. Failure receipts deliberately omit raw exception messages and source content. The byte cap is a transfer/context proxy, not measured token savings.

## Verification

Local Linux: 10 original tests failed against an initial stub (12 failures, 4 errors across assertions/subtests), then 10 passed; additional CLI test passed (11 total). A synthetic ~2.9-million-character JSON preserved the other record and produced a receipt below 512 bytes. Source unchanged, exclusive output, stale SHA, missing/duplicate fields, nonfinite and precision-loss values tested. No real project data, connector transport remediation, Windows independent execution or production adoption tested. Existing PR CI checks the fixture and selector index.

## Signed-zero regression (#33)

PR #36 review identified integer `-0` silently becoming `0`. Local red-green verification: four additional tests, eight expected failures across subtests and CLI before the fix, then all 15 JSON guard tests passed. Candidate failure leaves the source unchanged and creates no output. No Windows or production data tested. Main integration of PR #36 passed 132/132 before this follow-up; this PR's full CI remains to be checked.
