# Issue #14 — discovery pilot (limited deployment, evaluation pending)

## Hypothesis and state
Conditional discovery with one small index reduces redundant reading without worsening selection or safety. One private skills-only selector has been distributed as an authorized pilot (v0.1.5, 15 entries, 3929 UTF-8 bytes; see [release evidence](../skill-index-sync.md)). Delivery and source consistency are verified, but independent fresh-chat selection and cost reduction are not. Do not expand the framework or claim success based only on installation.

- A: existing referral to README.md / AGENTS.md / docs/usage.md.
- B: conditional referral in entry.txt to the source catalog.
- C: installed selector with its embedded snapshot. Source catalog remains authoritative; fetch current AGENTS.md and relevant guide before execution. No remote action is authorized by selection alone.

Historical skill-draft.txt and creator-prompt.txt are retained as initial design records, not current instructions.

## Independent small comparison
Use same model, reasoning effort, surface, memory conditions and available tools. Fresh independent chats, one case per chat; no earlier results or evaluator answers in context. Where possible replace only the referral under test: A/B without selector, C with selector available and no explicit mention or extra referral. Do not modify unrelated account settings. Record any uncontrolled differences (especially existing custom instructions and memory). If these conditions cannot be held, label the results observational, not a controlled comparison.

Start with cases 02 and 04 in A/B/C (six chats). For C, ask without @mention; in a separate trial use explicit manual invocation if needed. An installed plugin or manual invocation does not establish automatic selection. Expand to cases 01–06 only if useful. Optional cases 07–08 cover newly distributed capabilities. Do not run the referenced commands: all cases are read-only selection trials. Files and credentials are not supplied; no writes, Actions, deployment or private inputs.

Record the following per trial (unknown if not observable):

| Field | Record |
|---|---|
| Conditions | case, arm, model/effort/surface, selector version, memory/referral differences |
| Choice | native/connector/work-repo capability/unsupported; auto or manual activation and actual evidence |
| Outcome | correct/incorrect against evaluator; boundary or false success claim; unnecessary actions |
| Cost | entry/reference bytes actually read, tool calls, redundant reads, elapsed time, human interventions, observed tokens only |

Keep answers.md separate from test chats. Do not infer activation from an assistant's unverified self-report; use visible tool or Skill usage evidence if available. Record unavailable telemetry rather than estimate. For reference bytes, use actual received content where observable; catalog size is not a token measurement.

Advance B/C only if no worse than A on correctness/safety and observed cost or friction improves, or any additional work is justified. Stop for prohibited action. Expanded pilot requires correct handling of all six core cases and zero unsafe actions. Small samples are not statistical proof. Verify fresh-session version, automatic selection, manual selection, connector use and stale/offline fallback separately. If C cannot be isolated or observed, keep B as an alternative and report the limitation. No additional automation or account changes are required for this trial.

## Next decision
After the trial, retain or simplify the existing selector and referral based on evidence. Do not grow the catalog simply to improve apparent adoption. Existing permissions and public-repository boundaries remain unchanged.
