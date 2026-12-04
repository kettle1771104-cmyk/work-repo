# Index-first AI repository layout (#33)

This is a small opt-in pattern, not a universal mandatory scaffold. #14 is the external capability discovery layer; this guide is for navigation inside an individual repository. Preserve project instructions, security and data boundaries. No new always-loaded framework.

## Recommended structure and reading order

| Path | Purpose / initial budget (suggestion) |
|---|---|
| AGENTS.md | Required policy, permission boundaries, reading order, short commands; 4 KiB |
| CLAUDE.md | Reference the same policy, avoid duplicating it; 1 KiB |
| ROADMAP.md | Current phase, next priorities and exit conditions; 8 KiB |
| docs/task-index.json | Task → source of truth / targeted selectors / tests; 8 KiB |
| docs/topics/ | Current topic-specific specifications and rationale, loaded only as needed |
| src/, tests/ | Canonical implementation and targeted tests |
| dist/, history/ | Generated output and history; do not read wholesale |

Budgets are starting points, configurable by the project; do not remove necessary constraints to fit a number. README remains the human-facing introduction. Keep obsolete decisions in Git/PR/Issue or explicitly marked history, not competing active instructions. Client-specific support for AGENTS.md/CLAUDE.md references and automatic instruction loading must be checked in the actual client; a reference does not guarantee automatic loading.

At session start read required instructions, then the current roadmap when planning, then only the matching task index entry and referenced sections/symbols/tests. Prefer search or structured extraction over reading whole generated outputs. Use the work-repo-selector only for unresolved environment constraints, not on every task. Maintain the index alongside changes to sources and tests; do not use fixed line numbers.

## Minimal index example

For a synthetic Python repository, place an explicit index at docs/task-index.json (adapt paths and budgets to the actual repository):

```json
{
  "entrypoints": {
    "AGENTS.md": 4096,
    "CLAUDE.md": 1024,
    "ROADMAP.md": 8192,
    "docs/task-index.json": 8192
  },
  "tasks": {
    "edit-parser": [
      {"path": "docs/topics/parser.md", "heading": "## Input contract"},
      {"path": "src/parser.py", "symbol": "parse_record"},
      {"path": "data/schema.json", "key": "fields"},
      {"path": "tests/test_parser.py"}
    ]
  }
}
```

Each reference has a path and at most one selector. Path-only verifies a regular file exists; it does not read the contents. A heading checks an exact ATX heading line (not full Markdown parsing; a matching line inside a code block can satisfy it). A symbol checks a top-level Python function, async function or class by AST without importing it. A key checks a top-level JSON object key; this is not schema validation or data extraction. Use a short schema/index for large data, not a reference requiring full parsing of huge JSON.

## Read-only validation

Python 3.10+ standard library. In the authorized project environment, with a trusted stable checkout:

`python tools/repo_index_check.py . --index docs/task-index.json`

Copy or pin the reviewed tool into the target repository; do not run the target repository's CI in work-repo. Use this command in the target repository's existing read-only CI when entrypoints/index/referenced source changes. No arbitrary code execution, imports of referenced code, network, file writes or installation. Explicit references only, no repository-wide scan. Limits: 16 entrypoints, 64 tasks, 128 references, 1 MiB per file read (including index); no aggregate byte limit beyond these per-file/count limits. UTF-8 strict; bytes count the actual checkout including line endings (choose budget accordingly or pin LF in the project). Relative slash-separated paths only, no symlinks or traversal outside the root; not a hostile-filesystem security boundary. JSON duplicate keys rejected; standard-library JSON parsing is not a complete schema/strict JSON validator.

Exit 0 ok, 1 invalid reference/budget/content, 2 input error. JSON reports entrypoint total bytes, number of references, error locations by zero-based index in insertion order and error codes; no referenced file contents. Entry bytes are only successfully read entrypoints, not total input/output context. No token savings claim. Missing/invalid metadata stops validation, not automatic repair.

## Evaluation and next steps

Test a small adoption in an existing project: compare actual document bytes fetched, calls, task success and human intervention before/after; use measured tokens only where supported. If an index points to wrong canonical content, fix it even if the checker passes. No mandatory rewrite of established project structure. For bounded field/ID extraction, prefer existing jq or connector structured retrieval where sufficient; see [JSON guard](json-guard.md) for the limited local fallback.

Verification: local Linux Python 3.13.5, all 11 tests failed against a stub and passed after implementation, including actual UTF-8 budget, missing reference/selector, duplicate JSON keys, traversal/symlink and size limit. No real project migration or token measurements. PR regression and generated catalog consistency pending.

## Adoption pilot in work-repo (#33)

The actual [task index](task-index.json) provides seven topic routes with explicit path/heading/symbol references (29 references). AGENTS.md links to it without requiring every task to read it. Initial entry budgets 4096 bytes each; actual UTF-8 bytes at authoring: AGENTS 2667, task index 2405. Existing read-only CI checks the index against the actual repository checkout on index/referenced paths and tool changes. This is a real repository structural pilot, not an independent before/after session trial or measured token saving. Do not require all client environments to load it automatically. Initial CI pending on this change.

### Entry document size observation (2026-12-05 JST)

At main `42cc535`, the GitHub connector returned README.md (7704 UTF-8 bytes), AGENTS.md (2667), docs/usage.md (5361), and docs/task-index.json (2405). A full read of the former three would total 15732 document bytes; a full AGENTS+task-index read totals 5072, or 10660 fewer (67.8%) before task-specific documents. Both routes must still read the needed canonical guidance; if a known path or a smaller section suffices, use it directly. This arithmetic compares hypothetical full entry reads of the current documents, not before/after session performance, a mandatory baseline, total connector payload or actual tokens. In this observation the files were fetched explicitly to measure their lengths, not as independent trial arms. The real adoption is the maintained index and the CI check; independent task correctness and cost comparison remain open. Do not force additional reading to make a baseline look expensive.

## Cross-platform path regression (#50)
Reject case-insensitive .git components and any path component ending in a dot or ASCII space before filesystem access, on every OS. This conservative portable subset avoids Windows path aliases, not a general security boundary.

## Reported adoption outside work-repo (2026-12-05 JST)

An anonymized [#33 field report](https://github.com/kettle1771104-cmyk/work-repo/issues/33) records a 6000-byte roadmap budget catching a growth to 6103 UTF-8 bytes; consolidating completed work into a brief line plus index references reduced it to 4370 bytes (28.4% relative to 6103). Active priorities, history in Git and the existing budget were reportedly retained. This is evidence of a practical guardrail, not an independently reproduced measurement of task quality, model tokens or session cost. Prefer compacting obsolete narrative over relaxing the budget without reason.
