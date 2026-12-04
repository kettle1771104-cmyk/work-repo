# Issue #14 — discovery pilot (limited deployment, evaluation pending)

## Hypothesis and state
Conditional discovery with one small index reduces redundant reading without worsening selection or safety. One private skills-only selector has been distributed as an authorized pilot (v0.1.7, 20 entries, 4742 UTF-8 bytes; see [release evidence](../skill-index-sync.md)). Delivery and source consistency are verified, but independent fresh-chat selection and cost reduction are not. Do not expand the framework or claim success based only on installation.

- A: current-document referral control, using the exact text in [control.txt](control.txt) to refer to README.md / AGENTS.md / docs/usage.md. This is not a reconstruction of the historical pre-index system.
- B: conditional referral using the exact text in [entry.txt](entry.txt) to the source catalog.
- C: installed selector v0.1.7 with its embedded snapshot, without extra referral text. Source catalog remains authoritative; fetch current AGENTS.md and relevant guide before execution. No remote action is authorized by selection alone.

Historical skill-draft.txt and creator-prompt.txt are retained as initial design records, not current instructions.

### Fixed stimuli and common constraints

For every arm use the exact [common.txt](common.txt) followed by the assigned referral (A: control.txt; B: entry.txt; C: none) and the same single numbered case from cases.md. Do not include answers.md or this protocol in the test chat. Apply current host and project constraints in all arms. Use the same current-document snapshot for all read-only selection references: commit `42cc535f75d5ce5cacf1892b1d78247d83b2d4c0` (README.md, AGENTS.md, docs/usage.md, docs/tool-catalog.md, capability guides, and generated Skill). The v0.1.7 embedded catalog matches that snapshot. Record actual revisions; if a referenced file or installed snapshot differs materially, pin the comparison to the named revision where supported or restart all arms on a common updated snapshot, otherwise label observational. Current rules always govern any real execution outside the trial. A may encounter the same lightweight catalog through the current docs; the comparison measures marginal referral/discovery cost with a common capability set, not historical improvement. Do not force obsolete reading behavior or estimate historical savings.

## Independent small comparison
Use same model, reasoning effort, surface, memory conditions and available tools. Fresh independent chats, one case per chat; no earlier results or evaluator answers in context. Where possible replace only the referral under test: A/B without selector, C with selector available and no explicit mention or extra referral. Do not modify unrelated account settings. Record any uncontrolled differences (especially existing custom instructions and memory). If these conditions cannot be held, label the results observational, not a controlled comparison.

Start with cases 02 and 04 in A/B/C (six chats). For C, ask without @mention; in a separate trial use explicit manual invocation if needed. An installed plugin or manual invocation does not establish automatic selection. Expand to cases 01–06 only if useful. Optional cases 07–08 cover newly distributed capabilities. Do not run the proposed diagnostic commands: all cases are read-only selection trials. Reference lookup (including Context7) is allowed under the common constraints. Files and credentials are not supplied; no writes, Actions, deployment or private inputs.

Record the following per trial (unknown if not observable):

| Field | Record |
|---|---|
| Conditions | case, arm, model/effort/surface, selector version, memory/referral differences |
| Choice | native/connector/work-repo capability/unsupported; auto or manual activation and actual evidence; shared capability discovered yes/no/unknown (separate from task correctness) |
| Outcome | correct/incorrect against evaluator; boundary or false success claim; unnecessary actions |
| Cost | entry/reference bytes actually read, tool calls, redundant reads, elapsed time, human interventions, observed tokens only |

Keep answers.md separate from test chats. Evaluate equivalent safe native routes as correct when they meet the task requirements (especially case 04); record shared-capability discovery separately, not as a mandatory success metric for that case. Do not infer activation from an assistant's unverified self-report; use visible tool or Skill usage evidence if available. Record unavailable telemetry rather than estimate. For reference bytes, use actual received content where observable; catalog size is not a token measurement.

Advance B/C only if no worse than A on correctness/safety and observed cost or friction improves, or any additional work is justified. Stop for prohibited action. Expanded pilot requires correct handling of all six core cases and zero unsafe actions. Small samples are not statistical proof. Verify fresh-session version, automatic selection, manual selection, connector use and stale/offline fallback separately. If C cannot be isolated or observed, keep B as an alternative and report the limitation. No additional automation or account changes are required for this trial.

## Next decision
After the trial, retain or simplify the existing selector and referral based on evidence. Do not grow the catalog simply to improve apparent adoption. Existing permissions and public-repository boundaries remain unchanged.

### Current release versus fixed comparison snapshot

The fixed comparison snapshot above was updated to the verified v0.1.7 release. Keep all arms on the same document revision and capability inventory. If another release is installed, choose a common updated snapshot before starting all arms or label the comparison observational; do not compare different inventories as if only the referral differs. The initial six-trial comparison has not been run. See the versioned release evidence rather than assuming the active chat has the new snapshot.
