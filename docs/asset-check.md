# Offline static asset check (#12)

Use on a trusted, stable build tree in the approved project environment:
`python3 tools/asset_check.py dist --entry index.html --manifest model/model.json`
Repeat --manifest for explicitly known TensorFlow.js weightsManifest JSON files. No dependency installation or network access.

Checks HTML script src and stylesheet/preload/modulepreload links, local root-relative and relative paths, missing/empty files, simple HTML fallback signatures (including a leading UTF-8 BOM), JSON weightsManifest paths and nonempty weights files. Reports per-file byte count and SHA-256 for later comparison. Does not validate model architecture or weight tensor sizes or perform inference. Query/fragment ignored for local mapping; external references and HTML base are review (not followed); percent escapes, parent traversal, symlink paths and resolved file URLs ending in a slash are conservatively rejected. Up to 512 reference attempts, 2 MiB each HTML/JSON, 256 MiB each other file. This is for trusted, non-mutating build directories, not a sandbox for untrusted concurrent filesystem modifications. Output paths may disclose project structure; keep private results private.

Local result is not live HTTP/MIME or browser success. Explicit manifests only: no JS imports, runtime fetches, CSS url(), source maps or recursive arbitrary model discovery. For delivery, separately compare known asset hashes and MIME/status through an approved route and check actual browser/model operation in the originating project's CI. Never run that project's CI on work-repo.

Local red/green: 10 tests errored against empty-result stub, 10/10 passed implementation (normal fixture, missing JS, empty weight, invalid manifest, external URL, symlink, HTML fallback, base, encoded traversal, empty weightsManifest). CI [47228490728](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47228490728), job 144688988723: 44/44 regression tests passed, including 10 static asset tests and generated index consistency. No independent review or live asset traversal.
