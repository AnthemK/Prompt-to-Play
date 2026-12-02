#!/usr/bin/env python3
"""Push the prepared repositories from a terminal with normal network access."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGING = ROOT / '.repository-split'


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    state = json.loads((STAGING / 'status.json').read_text())
    names = ['vibe-kit', 'imagined-worlds', 'news-trace']
    repositories = {r['repository']: r for r in state['repositories']}
    def local_repo(name):
        return (ROOT / repositories[name].get('local_path', '.repository-split/' + name)).resolve()
    expected_heads = {r['repository']: r['head'] for r in state['repositories']}
    expected_urls = {
        'vibe-kit': 'git@github.com:AnthemK/vibe-kit.git',
        'imagined-worlds': 'git@github.com:AnthemK/imagined-worlds.git',
        'news-trace': 'git@github.com:AnthemK/news-trace.git',
        'prompt-to-play': 'git@github.com:AnthemK/Prompt-to-Play.git',
    }
    # Validate all local inputs before making any remote changes.
    for name in names:
        repo = local_repo(name)
        expected_format = 'sha1' if name == 'prompt-to-play' else 'sha256'
        if git(repo, 'rev-parse', '--show-object-format') != expected_format:
            raise RuntimeError('Unexpected object format: ' + name + '; expected ' + expected_format)
        if git(repo, 'remote', 'get-url', 'origin') != expected_urls[name]:
            raise RuntimeError('Unexpected origin: ' + name)
        if git(repo, 'branch', '--show-current') != 'main' or git(repo, 'status', '--porcelain'):
            raise RuntimeError('Expected a clean main branch: ' + name)
        if git(repo, 'rev-parse', 'HEAD') != expected_heads[name]:
            raise RuntimeError('Prepared commit changed; review it before pushing: ' + name)
        subprocess.run(['git', '-C', str(repo), 'fsck', '--full', '--no-dangling'], check=True)
    subprocess.run([sys.executable, 'forum-task-runner/scripts/privacy-check.py', '--history'],
                   cwd=local_repo('vibe-kit'), check=True)
    # Let SSH resolve its configured HostName/ProxyJump/ProxyCommand itself.
    # A separate HTTPS DNS probe can incorrectly reject a working SSH route.
    for name in names:
        repo = local_repo(name)
        print('Pushing ' + name, flush=True)
        # Regular push only: Git rejects divergent remote history; never force.
        subprocess.run(['git', '-C', str(repo), 'push', '-u', 'origin', 'main'], check=True)
        remote = git(repo, 'ls-remote', 'origin', 'refs/heads/main').split()
        if not remote or remote[0] != expected_heads[name]:
            raise RuntimeError('Remote verification failed: ' + name)
        state['remote_status'].setdefault(name, {}).update(
            pushed=True, verified_head=remote[0], empty=False, local_changes_pending_push=False)
        state['stage'] = 'remote pushes in progress; last verified: ' + name
        (STAGING / 'status.json').write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
        print('Verified ' + name + ': ' + remote[0], flush=True)
    placed = all(local_repo(name) == ROOT.parent / name for name in names)
    state['stage'] = ('all requested pushes verified; sibling placement complete; original contents retained for review'
                      if placed else 'all requested pushes verified; sibling placement pending')
    (STAGING / 'status.json').write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    print('Pushes verified. Repository descriptions and visibility still require GitHub review.')
    print('Original source directories remain intact; account data stays ignored in the new copies.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print('Stopped: ' + str(exc), file=sys.stderr)
        sys.exit(1)
