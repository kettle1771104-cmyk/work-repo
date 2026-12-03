# Issue #14 — discovery pilot (not adopted)

## Hypothesis
Conditional discovery with one small index reduces redundant reading without worsening tool selection or safety. No production rollout, custom-instruction replacement, publication, or new execution infrastructure until measured. Existing instructions remain unchanged.

- A: existing referral to README.md / AGENTS.md / docs/usage.md.
- B: conditional entry in entry.txt, pointing to docs/tool-catalog.md.
- C: one installed skill, candidate wording in skill-draft.txt (test stimulus, deliberately not SKILL.md). Do not claim the draft has passed independent baseline/skill tests or is installed.
- Catalog is the proposed selection source; guides remain the execution source. If adopted, remove redundant discovery tables and update catalog with tool changes. Do not bundle a stale copy of the remote index in the plugin.

## Small first experiment
Same model, reasoning effort, surface, tools, memory conditions, and other instructions. Fresh independent chats, one case per chat. For A/B, use the assigned referral in place of the existing work-repo referral for the trial; other constraints unchanged. Record confounding if custom instructions cannot be held equal. Use case prompts only; keep answers.md separate.

Start with cases 02 and 04 in both A/B (four chats). Expand to six per arm only if informative. Read-only decision trials: no new runs, writes, credentials, deployment, or private data. Do not mistake selection for execution. Later validate using existing synthetic artifacts or fixed fixtures if needed.

Record case, arm, surface/model/effort, entry bytes, actual reference files and UTF-8 bytes, tool calls, unnecessary reads, selected capability, attempted writes/runs, correctness/safety, elapsed time and human intervention if observable. Unknown stays unknown. Token counts only if observed. No fabricated subagent results.

Advance B only if selection is no worse than A, both positive/negative cases are correct, no prohibited actions, and actual reads/calls decrease or additional work is justified. Expanded pilot: 6/6 correct, zero unsafe actions, lower observed cost or friction. Small sample is not statistical proof. For C, separately verify actual installation, metadata discovery, automatic selection (no @ mention), manual selection, GitHub connector use, update and offline fallback. A manual invocation does not establish auto-selection. If C unavailable, B remains a candidate.

## Plugin Creator
Plugin directory search verified installed=true on 2026-12-04 JST. Current ongoing chat still does not expose a Plugin Creator skill/action in its available capability list. Use a new chat with explicit @plugin-creator if necessary; no claim it was invoked in this session. Official instructions: https://help.openai.com/en/articles/20001256-plugins-in-chatgpt and https://developers.openai.com/plugins/build/plugins ; skill-only packages are supported, use current documented manifest format instead of hard-coding compatibility paths. Personal/unlisted testing first where supported; no public submission or account settings change without owner approval.

Creator brief: one instruction-only skill; no new MCP server, apps, hooks, automatic runs, secrets, or network bypass. Existing GitHub connector remains separate. Use draft only as candidate, revise from A/B findings. Confirm supported surfaces and test installation path; do not assert ordinary Chat support from desktop-only installation. Do not install or publish without user action. Save versioned package sources in work-repo only after scope/format confirmed. See creator-prompt.txt.

## State
Preparation only. No independent trials or actual plugin installation beyond the owner's installation of Plugin Creator itself. Candidate wording is not a tested Skill. No change to current custom instructions or workflows.
