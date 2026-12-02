#!/usr/bin/env python3
"""Convert the three prepared repositories, retaining recoverable SHA-1 copies."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGING = ROOT / '.repository-split'
NAMES = ['vibe-kit', 'imagined-worlds', 'news-trace']


def git(repo, *args, **kwargs):
    return subprocess.check_output(['git', '-C', str(repo), *args], **kwargs)


def string(repo, *args):
    return git(repo, *args).decode().strip()


def tree(repo, commit):
    entries = {}
    for row in git(repo, 'ls-tree', '-rz', commit).split(b'\0'):
        if row:
            meta, path = row.split(b'\t', 1)
            mode, kind, oid = meta.split()
            if kind != b'blob':
                raise RuntimeError('Unsupported tree entry: ' + repr(path))
            entries[path] = (mode, oid.decode())
    return entries


def convert(old, new, work):
    new.mkdir()
    git(new, 'init', '--object-format=sha256', '-b', 'main')
    stream = work / (old.name + '.export')
    oldmarks = work / (old.name + '.sha1-marks')
    newmarks = work / (old.name + '.sha256-marks')
    with stream.open('wb') as f:
        subprocess.run(['git', '-C', str(old), 'fast-export',
                        '--show-original-ids', '--export-marks=' + str(oldmarks), 'main'], stdout=f, check=True)
    with stream.open('rb') as f:
        subprocess.run(['git', '-C', str(new), 'fast-import', '--quiet',
                        '--export-marks=' + str(newmarks)], stdin=f, check=True)
    before = dict(line.split() for line in oldmarks.read_text().splitlines())
    # fast-export's marks file includes commits only; recover blob marks from
    # the original-oid records in the binary stream as well.
    with stream.open('rb') as f:
        mark = None
        while True:
            line = f.readline()
            if not line:
                break
            if line.startswith(b'mark '):
                mark = line.split()[1].decode()
            elif line.startswith(b'original-oid '):
                before[mark] = line.split()[1].decode()
            elif line.startswith(b'data '):
                f.seek(int(line.split()[1]), 1)
    after = dict(line.split() for line in newmarks.read_text().splitlines())
    mapping = {oid: after[mark] for mark, oid in before.items()}
    git(new, 'reset', '--hard', 'main')
    commits = string(old, 'rev-list', '--reverse', '--topo-order', 'main').splitlines()
    if len(commits) != int(string(new, 'rev-list', '--count', 'main')):
        raise RuntimeError('Commit count changed')
    blobs = {}
    for commit in commits:
        target = mapping[commit]
        for fmt in ['%an%n%ae%n%at%n%ai%n%cn%n%ce%n%ct%n%ci', '%B']:
            if git(old, 'show', '-s', '--format=' + fmt, commit) != git(new, 'show', '-s', '--format=' + fmt, target):
                raise RuntimeError('Commit metadata changed: ' + commit)
        parents = [mapping[p] for p in string(old, 'show', '-s', '--format=%P', commit).split()]
        if parents != string(new, 'show', '-s', '--format=%P', target).split():
            raise RuntimeError('Commit topology changed: ' + commit)
        oldtree = tree(old, commit)
        expected = {p: (mode, mapping[oid]) for p, (mode, oid) in oldtree.items()}
        if expected != tree(new, target):
            raise RuntimeError('File tree changed: ' + commit)
        blobs.update({oid: mapping[oid] for _, oid in oldtree.values()})
    # Independently recompute every SHA-256 blob ID from its original bytes.
    proc = subprocess.Popen(['git', '-C', str(old), 'cat-file', '--batch'],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for oid, converted in blobs.items():
            proc.stdin.write((oid + '\n').encode())
            proc.stdin.flush()
            header = proc.stdout.readline().split()
            if len(header) != 3 or header[1] != b'blob':
                raise RuntimeError('Unexpected cat-file response')
            size = int(header[2])
            digest = hashlib.sha256(b'blob ' + str(size).encode() + b'\0')
            remaining = size
            while remaining:
                data = proc.stdout.read(min(remaining, 1024 * 1024))
                if not data:
                    raise RuntimeError('Truncated blob')
                digest.update(data)
                remaining -= len(data)
            if proc.stdout.read(1) != b'\n' or digest.hexdigest() != converted:
                raise RuntimeError('Blob bytes changed: ' + oid)
    finally:
        proc.stdin.close()
        proc.stdout.close()
        if proc.wait() != 0:
            raise RuntimeError('cat-file failed')
    for key in ['user.name', 'user.email']:
        git(new, 'config', key, string(old, 'config', key))
    git(new, 'remote', 'add', 'origin', 'git@github.com:AnthemK/' + old.name + '.git')
    git(new, 'config', 'push.default', 'simple')
    (new / '.git/description').write_text((old / '.git/description').read_text())
    desc = subprocess.run(['git', '-C', str(old), 'config', '--get', 'gitweb.description'], capture_output=True, text=True)
    if desc.returncode == 0:
        git(new, 'config', 'gitweb.description', desc.stdout.strip())
    mapfile = new / 'docs/migration/commit-map.json'
    manifest = json.loads(mapfile.read_text())
    for entry in manifest['history']:
        entry['destination_sha1_before_conversion'] = entry['destination']
        entry['destination'] = mapping[entry['destination']]
    manifest['source_object_format'] = 'sha1'
    manifest['destination_object_format'] = 'sha256'
    mapfile.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    report = {'source_format': 'sha1', 'destination_format': 'sha256',
              'verified_commits': len(commits), 'verified_unique_blobs': len(blobs),
              'verified': ['file bytes and modes at every commit', 'author and committer identities and timestamps',
                           'commit messages', 'parent graph'],
              'commits': [{'sha1': c, 'sha256': mapping[c]} for c in commits]}
    (new / 'docs/migration/sha256-conversion.json').write_text(json.dumps(report, indent=2) + '\n')
    with (new / 'MIGRATION.md').open('a') as f:
        f.write('\n## SHA-256 格式\n\n本地仓库已转换为 SHA-256，远端也须使用 SHA-256。'
                '原始源仓库仍为 SHA-1；文件内容、提交元数据与父子关系经逐提交验证。'
                '当前历史映射中的 destination 为 SHA-256；转换前提交编号另行保留。'
                '完整转换记录见 [SHA-256 核验](docs/migration/sha256-conversion.json)。'
                '配置 origin 不代表内容已上传。\n')
    git(new, 'add', '--all')
    if old.name == 'vibe-kit':
        subprocess.run([sys.executable, 'forum-task-runner/scripts/privacy-check.py'], cwd=new, check=True)
    git(new, 'commit', '-m', 'Record SHA-256 conversion and update migration mappings')
    if old.name == 'vibe-kit':
        subprocess.run([sys.executable, 'forum-task-runner/scripts/install-privacy-hooks.py'], cwd=new, check=True)
        subprocess.run([sys.executable, 'forum-task-runner/scripts/privacy-check.py', '--history'], cwd=new, check=True)
    git(new, 'fsck', '--full', '--no-dangling', stderr=subprocess.STDOUT)
    if string(new, 'status', '--porcelain'):
        raise RuntimeError('Dirty converted repository')
    for path in [stream, oldmarks, newmarks]:
        path.unlink()
    print(old.name, 'verified:', len(commits), 'commits;', len(blobs), 'unique blobs', flush=True)


def main():
    statefile = STAGING / 'status.json'
    state = json.loads(statefile.read_text())
    work = STAGING / '.sha256-ready'
    backup = STAGING / 'sha1-backup'
    if work.exists() or backup.exists():
        raise RuntimeError('Conversion directory already exists; refusing to overwrite')
    expected = {r['repository']: r['head'] for r in state['repositories']}
    for name in NAMES:
        old = STAGING / name
        if (string(old, 'rev-parse', '--show-object-format') != 'sha1'
                or string(old, 'status', '--porcelain')
                or string(old, 'branch', '--show-current') != 'main'
                or string(old, 'rev-parse', 'HEAD') != expected[name]):
            raise RuntimeError('Unexpected source state: ' + name)
    work.mkdir()
    for name in NAMES:
        convert(STAGING / name, work / name, work)
    # Only replace active paths after all three conversions pass verification.
    backup.mkdir()
    (backup / 'status-before-conversion.json').write_text(statefile.read_text())
    for name in NAMES:
        (STAGING / name).rename(backup / name)
        (work / name).rename(STAGING / name)
        for row in state['repositories']:
            if row['repository'] == name:
                row['head_before_sha256_conversion'] = row['head']
                row['head'] = string(STAGING / name, 'rev-parse', 'HEAD')
                row['object_format'] = 'sha256'
        remote = state['remote_status'][name]
        remote.pop('verified_head', None)
        remote.update(url='git@github.com:AnthemK/' + name + '.git',
                      pushed=False, origin_configured=True, expected_object_format='sha256')
        remote.pop('empty', None)
        remote['hash_format_basis'] = 'user-created remote; not queried from this sandbox'
    state['stage'] = 'SHA-256 local conversion verified; remote pushes pending'
    statefile.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    work.rmdir()
    print('Active repositories now use SHA-256. SHA-1 copies retained in:', backup)


if __name__ == '__main__':
    main()
