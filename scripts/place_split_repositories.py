#!/usr/bin/env python3
"""Place the three verified repositories alongside prompt-to-play, without deleting originals."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from reconcile_split_content import ROOT, STAGING, MANIFEST, files, signature

NAMES = ['vibe-kit', 'imagined-worlds', 'news-trace']


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()


def check_content(manifest, targets):
    for group in manifest['groups']:
        source = ROOT / group['source']
        actual_keys = set()
        for path in files(source):
            rel = path.relative_to(source)
            key = hashlib.sha256(rel.as_posix().encode()).hexdigest()
            actual_keys.add(key)
            entry = group['entries'].get(key)
            if entry is None or signature(path) != entry['signature']:
                raise RuntimeError('Source changed after verification: ' + group['source'])
            target = targets[group['repository']]
            if entry['location'] == 'active':
                dest = target / group['prefix'] / rel
            else:
                dest = target / '.migration-originals' / group['source'] / rel
            if signature(dest) != entry['signature']:
                raise RuntimeError('Destination does not match source: ' + group['source'])
        if actual_keys != set(group['entries']):
            raise RuntimeError('Source file set changed: ' + group['source'])
        actual_dirs = set()
        for base, _, _ in os.walk(source, followlinks=False):
            rel = Path(base).relative_to(source)
            key = hashlib.sha256(rel.as_posix().encode()).hexdigest()
            actual_dirs.add(key)
            mode = stat.S_IMODE(Path(base).stat().st_mode)
            if group['directories'].get(key) != mode:
                raise RuntimeError('Source directory changed: ' + group['source'])
            dest = targets[group['repository']] / group['prefix'] / rel
            if '.venv' in rel.parts:
                dest = targets[group['repository']] / '.migration-originals' / group['source'] / rel
            if not dest.is_dir() or stat.S_IMODE(dest.stat().st_mode) != mode:
                raise RuntimeError('Destination directory differs: ' + group['source'])
        if actual_dirs != set(group['directories']):
            raise RuntimeError('Source directory set changed: ' + group['source'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    statefile = STAGING / 'status.json'
    state = json.loads(statefile.read_text())
    manifest = json.loads(MANIFEST.read_text())
    if not manifest.get('all_source_files_verified'):
        raise RuntimeError('Content verification has not completed')
    targets = {r['repository']: (ROOT / r.get('local_path', '.repository-split/' + r['repository'])).resolve()
               for r in state['repositories']}
    for name in NAMES:
        repo = targets[name]
        destination = ROOT.parent / name
        if destination.exists() and destination != repo:
            raise RuntimeError('Destination already exists; will not overwrite: ' + str(destination))
        if git(repo, 'rev-parse', '--show-object-format') != 'sha256' or git(repo, 'status', '--porcelain'):
            raise RuntimeError('Expected a clean SHA-256 repository: ' + name)
        expected = next(r['head'] for r in state['repositories'] if r['repository'] == name)
        if git(repo, 'rev-parse', 'HEAD') != expected:
            raise RuntimeError('Prepared HEAD changed: ' + name)
        if git(repo, 'remote', 'get-url', 'origin') != 'git@github.com:AnthemK/' + name + '.git':
            raise RuntimeError('Unexpected remote URL: ' + name)
    check_content(manifest, targets)
    print('Complete source/destination verification passed.', flush=True)
    if args.check_only:
        return
    for name in NAMES:
        destination = ROOT.parent / name
        if targets[name] != destination:
            targets[name].rename(destination)
        targets[name] = destination
        for row in state['repositories']:
            if row['repository'] == name:
                row['local_path'] = '../' + name
        state['stage'] = 'placing sibling repositories; last placed: ' + name
        statefile.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
        print('Placed:', destination, flush=True)
    check_content(manifest, targets)
    for name in NAMES:
        subprocess.run(['git', '-C', str(targets[name]), 'fsck', '--full', '--no-dangling'], check=True)
        if git(targets[name], 'status', '--porcelain'):
            raise RuntimeError('Unexpected working-tree change after placement')
    state['stage'] = 'all four repositories are siblings; original project contents retained for user review'
    statefile.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    report = ROOT / 'REPOSITORY_SPLIT.md'
    if report.exists():
        message = ('<!-- placement-status:start -->\n'
                   '**平级放置已完成并通过复核。** 三个新仓库已位于 Projects 下，与原 prompt-to-play 平级。'
                   '原项目中待移出的内容仍保留，等待用户审阅；未执行删除。\n'
                   '<!-- placement-status:end -->')
        report.write_text(re.sub(r'<!-- placement-status:start -->.*?<!-- placement-status:end -->',
                                 message, report.read_text(), flags=re.S))
    print('Placement and verification complete. No original project content was deleted; stop for user review.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print('Stopped: ' + str(exc), file=sys.stderr)
        sys.exit(1)
