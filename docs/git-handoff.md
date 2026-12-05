# Git handoff: byte integrity and merged branch cleanup (#12, #10)

Use the target project's authorized environment. Prefer standard Git/GitHub operations. No new workflow, service, permissions change or private data transfer to work-repo.

## Byte-identical artifacts

Git's text normalization may intentionally change CRLF to LF at staging, while a checkout may restore CRLF. A working-tree hash alone cannot establish committed byte identity. For ordinary source code use the project's existing line-ending policy. For an artifact whose original bytes are the contract, preserve only its exact approved path with a scoped attribute such as:

```gitattributes
fixtures/example.csv -text
```

Review existing attributes, including clean/smudge filters, ident, working-tree-encoding and LFS. `-text` disables EOL normalization only; it is not a general guarantee that filters preserve bytes. Do not override security policy or LFS indiscriminately. If any other conversion is expected or uncertain, stop and choose an approved transfer path.

On a clean dedicated candidate branch, retain an independent source SHA-256 and size, check `git check-attr -a -- fixtures/example.csv` and `git ls-files --eol -- fixtures/example.csv`. Review and stage the scoped attribute. For an already tracked file, `git add --renormalize -- fixtures/example.csv` re-applies the attributes; for an untracked file, use normal `git add -- fixtures/example.csv`. Review staged paths; do not renormalize the whole repository. Do not infer byte identity from a clean diff or change global Git configuration.

At each stage hash the raw bytes:
- Original file, then staged stage-0 blob (`git cat-file blob :fixtures/example.csv`).
- After commit, the exact reviewed commit's blob (`git cat-file blob <commit>:fixtures/example.csv`).
- After permitted push, resolve the intended commit/path to its GitHub blob ID. Retrieve raw bytes, or strictly decode the REST Git blob response's base64 content; verify reported size and blob identity, then compare SHA-256 and size against the independent source. A text-only connector response is not proof of raw bytes. Use the approved checkout or a binary-safe API route instead.

Use binary-safe subprocess capture, e.g. Python subprocess.check_output without text=True and hashlib.sha256, not a PowerShell text pipeline or text redirection (version-dependent encoding/newlines). Git blob object IDs are not raw-file SHA-256 digests. On any mismatch, unavailable byte retrieval, nonzero command exit or moved branch/head, stop before promotion and report the affected stage. Keep sensitive paths/hashes/results in the target project's authorized records as appropriate.

### Fixture evidence

Git 2.47.3 on Linux, isolated temporary repository, local core.autocrlf=true, synthetic bytes a,b CRLF 1,2 CRLF (10 bytes). Source SHA-256 ea14f99c47575613ab22111122c847728c61007f6bfd7b062d02fcb99df3feb0; staged LF before fix 492d5ea496056f1a6a6592241032fab764c321596317930b4fa0e1e8bc3b7470. With path-specific -text and renormalization, staged and committed raw blob SHA-256 both matched the source. No GitHub blob retrieval, Windows independent rerun, real artifact or other filter/LFS behavior tested in this fixture. Windows observation comes from #12.

## Merged PR branch cleanup

First check repository metadata `delete_branch_on_merge` (read-only) and the owner's desired policy. GitHub's Settings → General → Pull Requests → Automatically delete head branches is the preferred mechanism if authorized. It requires admin permission; protection/rules and fork ownership can prevent automatic deletion. For fork PRs the head repository's setting applies. Do not change settings without authorization. In work-repo on 2026-12-04 JST the setting was true and the #40 topic branch was absent after the confirmed merge.

If auto-deletion is unavailable, prefer the authorized standard GitHub merged-PR delete action when applicable; for concurrent activity, use the guarded local Git alternative below. No one-off CI workflow to delete branches. If a suitable authorized environment is unavailable, leave the branch and report it.

Manual fallback checklist (one explicitly identified short-lived branch only):
1. Confirm PR is actually merged, intended base/repository, reviewed final head SHA and merge commit. Confirm the merge commit is reachable from the intended current base. For ordinary merge, verify head ancestry as well; squash/rebase changes commit IDs, so head ancestry alone cannot prove integration. For squash/rebase use verified merged PR metadata binding the final head and resulting integrated commit, not a failed ancestry check as permission to delete. If that binding cannot be established, stop.
2. Verify the head belongs to the intended repository, is not default/protected/release/shared or reused, is not referenced by another open PR (head or base), and no collaborator still needs it. GitHub may retarget other PRs when a branch is deleted. Unknown policy/dependencies mean stop.
3. Read the exact remote ref and verify it still equals the reviewed PR's final head SHA. An absent ref is already cleaned up; a moved ref is not eligible. Confirm the configured remote is the intended repository. Use only the authorized branch deletion operation with explicit expected-SHA lease, for example the following illustrative placeholders, replaced with verified literal values (not Issue text):

```sh
git push --force-with-lease=refs/heads/TOPIC:EXPECTED_HEAD_SHA origin :refs/heads/TOPIC
```

No broad force push, wildcard, default branch or protection override. A lease protects the ref identity, not PR dependencies, protection rules or the human agreement; do not use when branch ownership or concurrent collaboration is uncertain. A rejection or uncertain transport result requires re-reading the remote ref; do not blindly retry. Verify exact ref absence and retain PR/head/merge receipt. The owner can resolve outstanding branches separately; no bulk cleanup implied.

Synthetic local Git test (isolated bare remote): an explicit stale-head lease rejected deletion (exit 1) and retained updated head; the matching lease deleted only the topic (exit 0); main remained. This is a local Git transport test, not GitHub ruleset/protection or real branch-deletion validation. No real branch deletion or settings change in this task.

## References

- https://git-scm.com/docs/gitattributes
- https://git-scm.com/docs/git-push
- https://docs.github.com/en/rest/git/blobs
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-the-automatic-deletion-of-branches
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-branches-in-your-repository/deleting-and-restoring-branches-in-a-pull-request

## Large generated text: choose a transfer route before retrying (#10, #12)

Anonymized observations: read-only retrieval of multi-MB UTF-8 text succeeded, while complete replacement and a roughly 5.4 MB Git blob creation failed with an HTTP/2 body-reading error; smaller tree/commit/ref operations succeeded. This establishes a route-specific asymmetry, not a known size threshold or a server-wide outage. A Git blob API's nominal supported size is not a connector transport guarantee.

- After any uncertain write, read back the exact branch/head and affected path before retrying. If already committed, verify bytes and proceed; if state is unknown or moved, stop. Avoid repeated identical large writes.
- If output is reproducibly generated, transfer only the reviewed source change or compact guarded patch through the approved route, and regenerate in the **target project's** authorized checkout or existing isolated CI. Keep write access limited to the intended candidate branch; verify old source/head, expected changed paths, independent generated hashes, tests, and exact final commit before promotion. See [generation verification](generation-check.md) and [CI receipt](ci-receipt.md). Do not use a public work-repo workflow as a proxy, or enable credentials/permissions to make a failed transfer work.
- If raw bytes are the authority and cannot be regenerated, use a permitted binary-safe transfer route and the independent original manifest. The ability to download an Artifact or read text does not prove ability to write a Git blob. A listing, successful API response, or archive hash alone is not per-file byte verification.

The regeneration workflow is a procedure, not a universally tested transfer service; exact connector limits and target-specific final-head results remain unverified. Prefer this route choice to repeated large synthetic writes unless a concrete future use requires a threshold measurement.

### Reported recovery in an originating project

[#12 follow-up](https://github.com/kettle1771104-cmyk/work-repo/issues/12#issuecomment-7426301262) reports recovery from a roughly 5 MB generated-text connector write failure using the target repository's own narrowly scoped temporary generation workflow: candidate-branch/path filter, existing deterministic generator, generated-output comparison, diff check, stage only permitted generated files, ordinary non-force push, job-scoped contents:write, then remove the temporary workflow and launch normal read-only verification of the final head. The generated blob update was reported confirmed; final verification conclusion was not included in that report. This demonstrates a practical route reported by the originating project, not a new work-repo hosted write test or a general guarantee. Do not repeat the size probe or create a reusable privileged workflow unless actual repeated demand warrants it.

### Generated push rejection (#10)

A [reported field case](https://github.com/kettle1771104-cmyk/work-repo/issues/10#issuecomment-7427518671) distinguished successful candidate tests from rejected remote pushes: one included a persistent workflow-file change lacking the required permission, another was rejected after a concurrent non-force update. Make necessary permanent workflow edits through normal authorized repository operations first; generated bot commits are restricted to the explicit reviewed generated-output paths, excluding workflow changes. Do not broaden permissions to deliver an unrelated workflow change. Treat non-force rejection as protection, read back current remote head and affected paths, stop or rebase/revalidate only the necessary changes, and verify the exact received commit and its CI before promotion. This is reported target-project evidence, not a new remote push experiment here.
