# Saved input contract check (#13, related #10/#11)

Minimal read-only Python standard-library CLI for saved flat CSV/JSON records. It is not a downloader, generic schema engine, or computation runner. Use the originating project's authorized environment; never upload private inputs, contracts, receipts or source data to public work-repo CI.

Prepare an independent contract before inspecting the acquired input. Synthetic example:

```json
{"columns":["id","date","value"],"key":["id","date"],"date_column":"date","start":"2026-01-01","end":"2026-01-02","expected_keys":[["a","2026-01-01"],["a","2026-01-02"]]}
```

```csv
id,date,value
a,2026-01-01,0
a,2026-01-02,1
```

`python tools/input_check.py input.csv --contract contract.json --format csv`

Use --format json for an array of objects with the same exact keys and string-valued cells. UTF-8 with optional BOM. No coercion of numeric, boolean or null values; this initial contract is deliberately text-row only. CSV header must match ordered columns exactly; JSON object field order does not matter. All cells must be nonblank. Composite keys use exact text equality; date must be a key column and strictly YYYY-MM-DD within the inclusive range. Expected keys, when supplied, must be independently enumerated (do not infer them from the input); no assumption of daily/calendar completeness. Missing keys yield incomplete if no other errors; unexpected keys, duplicate keys, wrong schema, empty rows or invalid dates yield invalid. Without expected_keys the result is incomplete even if format is correct. Coverage describes the valid unique key set only; always use overall status to judge admissibility. No domain-specific numeric/value correctness or external availability check.

Input/contract read cap 5 MiB each, 50,000 rows/expected keys, up to 128 columns; Python CSV parser's field limit also applies. JSON duplicate object keys and nonstandard NaN/Infinity are rejected. CSV uses the standard strict parser, not a comprehensive RFC validator. Output contains counts, finding codes, size and SHA-256 of fully read input, not row values or paths. For oversize files the byte count is only the bounded read length, and SHA-256 is absent. The hash is an identity check, not a data correctness or privacy guarantee. Exit 0 only for ok; 1 invalid/incomplete/limit; 2 invalid contract or input access error.

## Retry and handoff

Keep acquisition status, raw input identity, input validation status, and downstream calculation result separate. The CLI reports acquisition and computation as not_checked. Preserve original input/contract privately and compare their independently recorded hashes on retry. Do not replace earlier evidence with a later successful receipt. On incomplete/invalid input, stop downstream work and resolve the missing coverage or schema discrepancy with the owner; do not silently fill data or relax the expected key set. Real retry/commit identity remains the originating project's responsibility (see resume-fixture.md).

Verification: local synthetic 12/12 passed, following a stub run with 11 failures and one error (missing contract validation). No live acquisition or project-specific data tested. PR regression and index consistency are checked by the existing workflow. No new runner/service.

PR #26 merged. [PR CI](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47235952014) and [main integration CI](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47236699884) each passed 103/103 Python tests and generated index consistency. See [adoption handoff](issue-13-handoff.md).
