# CLI compatibility fixture — 2026-12-04 JST

Bounded feasibility spike. Test preinstalled Ubuntu 24.04 runner tools, not a remote shell or a package installation service. No arbitrary arguments, user files, external network requests or secrets. Fixed synthetic data only. Context7 consulted for FFmpeg sine filter parameters and PCM generation. No dependency installation; versions recorded, not fully pinned. Windows not tested.

Tests:
- Node JSON -> jq sum = 10.
- Git temporary repository staging, no remote.
- curl -> loopback Python HTTP fixture with exact JSON result.
- FFmpeg generates 0.25 s synthetic 440 Hz mono PCM WAV at 16 kHz; ffprobe metadata and Python wave validate 4000 frames, 16-bit and nonempty audio.
- Records Python, Node, Git, curl, jq, FFmpeg and ffprobe versions and individual check outcomes. Missing tools or failed checks produce nonzero exit and retained result if generated.

Run locally on a suitable POSIX environment using python3 tools/cli_smoke.py. Owner Issue [work-repo] cli-smoke or relevant main push, with exact case validation before executing fixtures. No third-party content or project audio is transferred. No separate TDD cycle or independent review for this spike. Remote run [47220465540](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47220465540) failed overall: Python/Node/jq, Git and curl checks passed; FFmpeg and ffprobe absent (FileNotFoundError). Artifact 15782275646 uploaded. No dependency installation attempted. Audio compatibility remains open.

### Inherited Git configuration errors

If the Git fixture fails with a missing indexed configuration key/value, use the [read-only Git configuration preflight](permission-probe.md#inherited-indexed-git-configuration-2026-12-04-13) in the same approved launch context and the control. This smoke test still uses the inherited environment; it does not automatically sanitize or retry a failed command. Treat configuration failure separately from denied access. Do not change ordinary Git settings or remove policy-provided configuration.

### Windows Claude Code CLI が見つからない場合

[起動前診断と復旧手順](windows-claude-cli.md)を先に参照。Ubuntuの固定CLI smokeはWindowsの実CLI検出・認証の代替ではない。
