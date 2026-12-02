#!/usr/bin/env python3
"""Copy and verify all source files before removing anything from the umbrella repo.

Only works inside the original workspace. Conflicting originals are retained in
each target's ignored .migration-originals directory. Private account data stays
under forum-task-runner/.data; no credential contents or filenames are printed.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat

ROOT = Path(__file__).resolve().parents[1]
STAGING = ROOT / '.repository-split'
SPECS = [('Novel', 'imagined-worlds', ''), ('vibe-kit', 'vibe-kit', ''),
         ('photo-to-jpg', 'vibe-kit', 'photo-to-jpg'),
         ('forum-task-runner', 'vibe-kit', 'forum-task-runner'),
         ('news-trace', 'news-trace', '')]
MANIFEST = STAGING / 'content-verification.json'


def signature(path):
    info = path.lstat()
    if path.is_symlink():
        payload = os.readlink(path).encode()
        return {'kind': 'symlink', 'sha256': hashlib.sha256(payload).hexdigest(),
                'mode': stat.S_IMODE(info.st_mode)}
    if not path.is_file():
        raise RuntimeError('Unsupported filesystem entry; no source was deleted')
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    return {'kind': 'file', 'sha256': digest.hexdigest(),
            'bytes': info.st_size, 'mode': stat.S_IMODE(info.st_mode)}


def files(root):
    for base, dirs, names in os.walk(root, followlinks=False):
        if '.git' in dirs:
            raise RuntimeError('Unexpected nested Git repository in source')
        for name in list(dirs):
            p = Path(base) / name
            if p.is_symlink():
                dirs.remove(name)
                yield p
        for name in names:
            yield Path(base) / name


def destinations():
    state = json.loads((STAGING / 'status.json').read_text())
    return {row['repository']: (ROOT / row.get('local_path',
            '.repository-split/' + row['repository'])).resolve()
            for row in state['repositories']}


def main():
    targets = destinations()
    result = {'schema': 1, 'source_deleted': False, 'groups': []}
    for source, name, prefix in SPECS:
        original = ROOT / source
        target = targets[name]
        before = {p.relative_to(original).as_posix(): signature(p) for p in files(original)}
        entries = {}
        counts = {'source_files': len(before), 'active': 0, 'preserved_original': 0,
                  'bytes': sum(v.get('bytes', 0) for v in before.values())}
        directories = {}
        # Preserve empty directories too; virtual environments are archived only.
        for base, dirs, _ in os.walk(original, followlinks=False):
            rel = Path(base).relative_to(original)
            dest = target / prefix / rel
            if '.venv' in rel.parts:
                dest = target / '.migration-originals' / source / rel
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copystat(Path(base), dest, follow_symlinks=False)
            directories[hashlib.sha256(rel.as_posix().encode()).hexdigest()] = stat.S_IMODE(Path(base).stat().st_mode)
        for relative, sig in before.items():
            rel = Path(relative)
            src = original / rel
            dest = target / prefix / rel
            location = 'active'
            if dest.is_file() and not dest.is_symlink():
                current = signature(dest)
                if all(current.get(k) == sig.get(k) for k in ['kind', 'sha256', 'bytes']):
                    # Git records only the executable bit, not private read modes.
                    os.chmod(dest, sig['mode'])
            if '.venv' in rel.parts or (dest.exists() or dest.is_symlink()) and signature(dest) != sig:
                if source == 'forum-task-runner' and rel.parts[0] == '.data':
                    raise RuntimeError('Private destination differs; refusing to overwrite account data')
                location = 'preserved_original'
                dest = target / '.migration-originals' / source / rel
            if dest.exists() or dest.is_symlink():
                if signature(dest) != sig:
                    raise RuntimeError('An archived original differs; refusing to overwrite it')
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest, follow_symlinks=False)
            if signature(dest) != sig:
                raise RuntimeError('Copied file failed verification')
            key = hashlib.sha256(relative.encode()).hexdigest()
            entries[key] = {'location': location, 'signature': sig}
            counts[location] += 1
        after = {p.relative_to(original).as_posix(): signature(p) for p in files(original)}
        if before != after:
            raise RuntimeError('Source changed during copy; rerun after stopping active tools')
        result['groups'].append({'source': source, 'repository': name, 'prefix': prefix,
                                 **counts, 'entries': entries, 'directories': directories})
        print(source, '->', name, counts, flush=True)
    result['all_source_files_verified'] = True
    MANIFEST.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print('All source files preserved and verified; original directories were not deleted.')


if __name__ == '__main__':
    main()
