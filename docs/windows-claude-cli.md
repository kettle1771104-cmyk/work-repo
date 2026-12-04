# Windows Claude Code CLI preflight (#29; related #13/#14)

Use only on the authorized Windows machine and in the intended launch context (interactive shell, agent child or scheduled task as applicable). Desktop installation, CLI discovery, binary launch, authentication and task execution are separate checks. Do not use public CI for authenticated reviews. No new runner, automatic installer, login, permission change or PATH mutation is provided.

## 1. Discover without executing a candidate

In PowerShell, inspect locally:

```powershell
Get-Command claude -All -ErrorAction SilentlyContinue | Select-Object CommandType, Name, Source
where.exe claude
Test-Path -LiteralPath (Join-Path $env:USERPROFILE '.local\bin\claude.exe') -PathType Leaf
winget list --id Anthropic.ClaudeCode --exact
```

If WinGet is unavailable, record that lookup as not_checked. Its package list is not an exhaustive inventory. A missing PATH resolution does not mean the executable is absent. Native install location above is documented by Anthropic. Inspect command precedence and identity; a Desktop alias, WindowsApps entry, wrapper or function is not proof of a working Code CLI. Do not execute an unknown candidate. Do not search private folders indiscriminately. If the trusted native executable exists, use its absolute path without changing PATH. If a Desktop alias shadows the CLI, consult official troubleshooting; updating Desktop or PATH requires separate approval.

## 2. Approved portable recovery when no trusted CLI is available

Use the vendor's current supported distribution, or stop if installation/download is not authorized. The observed Windows x64 case used the official WinGet portable package. Inspect the current exact package, version, architecture, installer type, URL and SHA-256 locally:

```powershell
winget show --id Anthropic.ClaudeCode --exact --source winget
```

If a compatible portable installer is available and the operator approves, obtain the exact artifact selected in that metadata into a dedicated trusted temporary directory (not a repository). WinGet download supports exact version, architecture, installer type and download directory; see the official documentation below. Select the version and architecture from the actual metadata, not a hard-coded historical example. Do not automatically accept agreements, ignore hash errors, disable security controls or use unverified mirrors. Verify the downloaded executable against that version/architecture's expected SHA-256 and verify Authenticode status and expected publisher before execution. A valid signature from an unrelated publisher is not sufficient. If metadata, file identity, hash, signature, publisher, or approval is uncertain, stop. Never reuse a writable shared temporary binary of uncertain origin.

```powershell
# $exe is the operator-selected absolute path to the verified executable.
Get-FileHash -LiteralPath $exe -Algorithm SHA256
Get-AuthenticodeSignature -LiteralPath $exe
```

Inspect these results privately, not as public logs. Do not run a downloaded installer or change installation settings as part of preflight. Use a confirmed standalone CLI executable only. Keep the file under the operator's control and recheck integrity if it changes. No download/installation is required when an approved CLI already exists.

## 3. Confirm launch, then authentication

With the verified executable's absolute path in $exe, run each separately, locally. Capture exit status immediately and inspect output only in the approved private environment.

```powershell
& $exe --version
$versionExit = $LASTEXITCODE
# Continue only if this is the expected Claude Code CLI and exit is 0.
& $exe auth status
$authExit = $LASTEXITCODE
```

Current CLI reference documents JSON as the default auth status output, exit 0 for logged in and 1 for not logged in. Some versions differ; unsupported command, timeout, launch failure, unexpected output or ambiguous exit is unknown, not a login verdict. Do not blindly run the second command after failure. Check intended account/provider and billing context privately. Authentication success does not demonstrate usable review quota, permission compliance or task success. No auth login/logout, token generation or use of credentials in another service. Use the official user-controlled login troubleshooting path if needed. Do not transfer raw authentication output, account/organization identifiers, paths or credentials to public issues/artifacts or chat.

## 4. Handoff

Record only anonymized stage outcomes: discovery (missing/shadowed/verified candidate/unknown), binary (version confirmed/launch failed/not_checked), authentication (logged in/not logged in/unknown/not_checked), task (not_checked until independent task evidence). Record actual version and environment privately. Once preflight succeeds, use [permission probe](permission-probe.md) and [adoption handoff](issue-13-handoff.md) only when relevant; do not conflate them with preflight. If a blocked command cannot run in the target context, stop rather than escalate or bypass policy. Keep the normal installed CLI and authentication unchanged.

## Evidence and references

Issue #29 reports a Windows x64 portable executable verified against SHA-256 and Authenticode, successful absolute-path version and authentication checks, without permanent configuration changes. This is a reported adoption observation, not independently reproduced by this documentation change. The exact package version/hash intentionally are not frozen here. No local Windows, binary download, authentication, or review run was performed for this PR. Official documentation consulted 2026-12-04:
- [Anthropic installation and login troubleshooting](https://code.claude.com/docs/en/troubleshoot-install)
- [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference)
- [Microsoft WinGet download](https://learn.microsoft.com/en-us/windows/package-manager/winget/download)
