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
Local tests: 6/6 passed after failing against a stub (five assertion failures, one missing archive error). Generated snapshot 2454 UTF-8 bytes, catalog SHA-256 2858f57c4f6fa5b8ab01fdfa24db582c925606d2bfe2be14aba3bd23e5317458, SKILL.md SHA-256 ad31c366ed327bff0437270de58ea85ea5ad6024866b13e81e0f0ecf96d1ac67. The local private update archive was parsed and inspected, preserving both manifests apart from version, and skill content compared byte-for-byte. Remote CI and actual plugin update/read-back not yet verified. No independent fresh-chat behavior or token-cost trial yet; #14 remains open.
