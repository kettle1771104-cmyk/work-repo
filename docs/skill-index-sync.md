# Skill index synchronization (#14)
## Decision
Keep one private selector skill, with an embedded discovery snapshot generated from docs/tool-catalog.md. The source catalog is authoritative; the generated skill is not an execution authority. Prefer existing native tools; the snapshot can answer known capability selection without GitHub. For unknown capabilities or latest inventory, read the catalog. Before acting, fetch current AGENTS.md and relevant guide; fail closed if unavailable. No new server, credentials, scheduled sync or automatic account publication.

## Maintenance
When capability IDs, applications, boundaries, evidence status or guide paths change, edit docs/tool-catalog.md. Run:
- python3 tools/sync_skill_index.py --generate
- python3 tools/sync_skill_index.py --check
- python3 -m unittest discover -s tests -p 'test_*.py' -v

Commit source + generated skills/work-repo-selector/SKILL.md together. CI checks affected paths only. No commit-based auto-deployment. The catalog SHA-256 identifies the source snapshot, not a security signature. Changes outside the catalog/template do not require release.

## Private release (on demand)
Read the current owned plugin's manifest files and current release ID using Plugin Creator; keep actual account metadata out of the public repository. Put the two unchanged source manifests (plugin.json and .codex-plugin/plugin.json) in a private local directory. Run `python3 tools/sync_skill_index.py --package PRIVATE_MANIFEST_DIRECTORY --out /absolute/private/update.zip` with output outside this repository. This preserves metadata, bumps the existing patch version and includes the generated SKILL.md only; current release identity must still be guarded by the supported Creator update action. Review package and compare generated content to live release, update only if needed, verify read-back; do not change permissions or visibility. The public CI never receives or publishes private manifests. An update ZIP is private and must not be committed or uploaded to public Actions.

## Evidence and limits
Local tests: 6/6 passed after failing against a stub (five assertion failures, one missing archive error). Generated snapshot 2454 UTF-8 bytes, catalog SHA-256 2858f57c4f6fa5b8ab01fdfa24db582c925606d2bfe2be14aba3bd23e5317458, SKILL.md SHA-256 ad31c366ed327bff0437270de58ea85ea5ad6024866b13e81e0f0ecf96d1ac67. The local private update archive was parsed and inspected, preserving both manifests apart from version, and skill content compared byte-for-byte. Remote CI [47226840156](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47226840156) succeeded: index consistency check, 22/22 Python regression tests. Private selector v0.1.1 saved by Plugin Creator and read back; bundled SKILL.md exactly matched the committed generated content, both manifests had matching versions, default prompt preserved, USER scope and PRIVATE discoverability unchanged. Existing ongoing chat's skill loader did not yet return the new bytes; fresh-session activation not verified. No private manifest, plugin account identifier or update archive stored in the public repository. No independent fresh-chat behavior or token-cost trial yet; #14 remains open.

## v0.1.2 (2026-12-04 JST)
Batched sitemap and static asset capabilities into eight entries, 2736 bytes. Catalog SHA-256 60de932abe00e0a07b23af99387dfeae070eb8c579f67abbffb5e046884428cd. CI run 47228490728 passed 44/44 regression tests and index consistency. Private release saved and read-back matched the committed SKILL.md, manifest versions and default prompt preserved; personal scope/private visibility unchanged. Existing session loader did not yet return the new bytes. No independent fresh-chat selection trial. No private manifest/archive committed.

## v0.1.3 (2026-12-04 JST)
Batched permission and Windows task-status capabilities: ten entries, 3100 bytes. Catalog SHA-256 545008f879c80e3e3c530ce4b1f3352623f45288f668549a925d32282c544a72. CI run 47229892770 passed 50/50 and index consistency; Windows run 47229893218 passed 19/19 fixture assertions. Private selector release saved and read back: SKILL.md exactly matched repository, version/default prompt preserved, USER/PRIVATE unchanged. Existing session skill loader still returned older content. Fresh-chat behavior and owner's task query remain unverified. Private metadata and archive not committed.

## v0.1.4 (2026-12-04 JST)
Batched the merged resume-fixture, input-check and direct TCP receipt comparison changes: 12 catalog entries, 3437 bytes. Catalog SHA-256 d7aea19b5f4ee90e6ab6b511d5cd07973272266d79d5d16f1e911f29965c6008. Main integration commit 36e4708af2a9e28048f73e63d3c16d92f0a4c6f2, CI run 47236699884 passed 103/103 tests and index consistency. Private release saved and read back; bundled Skill matched the committed generated content, both manifest versions and default prompt verified, USER/PRIVATE unchanged. No independent fresh-chat behavior or token-cost test in this release. No private manifests/archive committed.
