"""Generate and verify a lightweight Skill index; package private updates locally."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = 'skills/work-repo-selector/SKILL.md'
MARKER = '{{CATALOG}}'


def render(template, catalog):
    if template.count(MARKER) != 1 or not catalog.strip():
        raise ValueError('expected exactly one catalog marker and a nonempty catalog')
    digest = hashlib.sha256(catalog.encode('utf-8')).hexdigest()
    return template.replace(MARKER, f'<!-- Catalog SHA-256: {digest} -->\n' + catalog.rstrip())


def check(path, expected):
    return path.is_file() and path.read_bytes() == expected.encode('utf-8')


def package(source, out, skill):
    paths = ['plugin.json', '.codex-plugin/plugin.json']
    manifests = [json.loads((source / p).read_text(encoding='utf-8')) for p in paths]
    version = manifests[0].get('version')
    if not isinstance(version, str) or not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', version):
        raise ValueError('expected strict major.minor.patch version')
    if any(m.get('name') != 'work-repo-selector' or m.get('version') != version for m in manifests):
        raise ValueError('manifest identity or version mismatch')
    major, minor, patch = map(int, version.split('.'))
    for m in manifests:
        m['version'] = f'{major}.{minor}.{patch+1}'
    # Private inputs stay local. Exclusive creation avoids overwriting a package.
    with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path, manifest in zip(paths, manifests):
            archive.writestr(path, json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
        archive.writestr(SKILL, skill)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--generate', action='store_true')
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--package', type=Path, metavar='PRIVATE_MANIFEST_DIRECTORY')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    content = render((ROOT/'docs/discovery-pilot/skill-template.md').read_text(encoding='utf-8'),
                     (ROOT/'docs/tool-catalog.md').read_text(encoding='utf-8'))
    target = ROOT/SKILL
    if args.generate:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content.encode('utf-8'))
    elif not check(target, content):
        raise SystemExit('Skill index stale: regenerate and review before release')
    elif args.package:
        if not args.out:
            parser.error('--package requires --out')
        if args.out.resolve().is_relative_to(ROOT.resolve()):
            parser.error('private update archive must be outside the repository')
        package(args.package, args.out, content)
    print(f'Skill index: {len(content.encode("utf-8"))} bytes')


if __name__ == '__main__':
    main()
