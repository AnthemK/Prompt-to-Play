#!/usr/bin/env python3
"""Prepare independent repositories without changing the source history or data.

Uses only Git and the Python standard library. Never creates remote repositories,
pushes, deletes source directories, or copies ignored account data.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess


SOURCE = Path(__file__).resolve().parents[1]
SPECS = {
    'vibe-kit': [('vibe-kit/', ''), ('photo-to-jpg/', 'photo-to-jpg/'),
                 ('forum-task-runner/', 'forum-task-runner/')],
    'imagined-worlds': [('Novel/', '')],
    'news-trace': [('news-trace/', '')],
}
VISIBILITY = {'prompt-to-play': 'public', 'vibe-kit': 'public',
              'imagined-worlds': 'private', 'news-trace': 'private'}
REMOTE_URLS = {
    'Prompt-to-Play': 'git@github.com:AnthemK/Prompt-to-Play.git',
    'vibe-kit': 'git@github.com:AnthemK/vibe-kit.git',
    'imagined-worlds': 'git@github.com:AnthemK/imagined-worlds.git',
    'news-trace': 'git@github.com:AnthemK/news-trace.git',
}
DESCRIPTIONS = {
    'imagined-worlds': 'A creative workspace for imagined worlds, original fiction, and shared storytelling systems.',
    'news-trace': 'Source-linked news tracking, thematic research, and evidence-based briefing workflows.',
}


def git(repo, *args, **kwargs):
    return subprocess.check_output(['git', '-C', str(repo), *args], **kwargs)


def write(repo, name, content):
    p = repo / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')


def mapped_path(path, spec):
    if path.startswith(b'"'):
        escapes = {b'n': b'\n', b'r': b'\r', b't': b'\t', b'b': b'\b',
                   b'f': b'\f', b'v': b'\v', b'a': b'\a'}
        def unescape(match):
            value = match.group(1)
            return bytes([int(value, 8)]) if value[:1] in b'01234567' else escapes.get(value, value)
        path = re.sub(rb'\\([0-7]{1,3}|.)', unescape, path[1:-1])
    for old, new in spec:
        if path.startswith(old.encode()):
            return new.encode() + path[len(old.encode()):]
    raise ValueError('Unmapped exported path: ' + repr(path))


def quote_path(path):
    return (b'"' + path.replace(b'\\', b'\\\\').replace(b'"', b'\\"')
            .replace(b'\n', b'\\n').replace(b'\r', b'\\r').replace(b'\t', b'\\t') + b'"')


def extract(repo, spec, source_sha, output):
    """Filter paths in a binary fast-export stream, preserving commit metadata."""
    raw = output / (repo.name + '.export')
    mapped = output / (repo.name + '.import')
    marks = output / (repo.name + '.marks')
    with raw.open('wb') as f:
        subprocess.run(['git', '-C', str(SOURCE), '-c', 'core.quotepath=false',
                        'fast-export', '--show-original-ids', '--signed-tags=strip',
                        '--tag-of-filtered-object=drop', 'main', '--',
                        *[old.rstrip('/') for old, _ in spec]], stdout=f, check=True)
    commit_marks = {}
    kind = None
    mark = None
    with raw.open('rb') as src, mapped.open('wb') as dst:
        while True:
            line = src.readline()
            if not line:
                break
            if line.startswith(b'commit '):
                kind = 'commit'
            elif line == b'blob\n':
                kind = 'blob'
            elif line.startswith(b'mark '):
                mark = line.split()[1].decode()
            elif line.startswith(b'original-oid ') and kind == 'commit':
                commit_marks[mark] = line.split()[1].decode()
            elif line.startswith(b'M '):
                fields = line.rstrip(b'\n').split(b' ', 3)
                path = fields[3]
                line = b' '.join(fields[:3]) + b' ' + quote_path(mapped_path(path, spec)) + b'\n'
            elif line.startswith(b'D '):
                line = b'D ' + quote_path(mapped_path(line[2:].rstrip(b'\n'), spec)) + b'\n'
            elif line.startswith((b'R ', b'C ')):
                raise ValueError('Unexpected rename/copy command in export')
            dst.write(line)
            if line.startswith(b'data '):
                left = int(line.split()[1])
                while left:
                    chunk = src.read(min(left, 1024 * 1024))
                    if not chunk:
                        raise ValueError('Truncated fast-export data')
                    dst.write(chunk)
                    left -= len(chunk)
    # Extract against the SHA-1 source first; convert the verified result with
    # convert_split_to_sha256.py so the original/new hash mappings stay auditable.
    git(repo, 'init', '--object-format=sha1', '-b', 'main')
    with mapped.open('rb') as f:
        subprocess.run(['git', '-C', str(repo), 'fast-import', '--quiet',
                        '--export-marks=' + str(marks)], stdin=f, check=True)
    imported = dict(line.split() for line in marks.read_text().splitlines())
    commit_map = [{'source': old, 'destination': imported[m]}
                  for m, old in commit_marks.items()]
    git(repo, 'reset', '--hard', 'main')
    # Compare every imported file mode/path/blob with the source snapshot.
    expected = {}
    for record in git(SOURCE, 'ls-tree', '-rz', source_sha).split(b'\0'):
        if not record:
            continue
        meta, path = record.split(b'\t', 1)
        if any(path.startswith(old.encode()) for old, _ in spec):
            expected[mapped_path(path, spec)] = meta
    actual = {}
    for record in git(repo, 'ls-tree', '-rz', 'HEAD').split(b'\0'):
        if record:
            meta, path = record.split(b'\t', 1)
            actual[path] = meta
    if expected != actual:
        raise RuntimeError('Imported tree differs from source: ' + repo.name)
    for entry in commit_map:
        for field in ['%an%n%ae%n%aI%n%cn%n%ce%n%cI', '%B']:
            if git(SOURCE, 'show', '-s', '--format=' + field, entry['source']) != git(
                    repo, 'show', '-s', '--format=' + field, entry['destination']):
                raise RuntimeError('Commit metadata differs: ' + entry['source'])
    raw.unlink()
    mapped.unlink()
    marks.unlink()
    return commit_map, len(expected)


def configure(repo, remote_name):
    for key in ['user.name', 'user.email']:
        git(repo, 'config', key, git(SOURCE, 'config', key).decode().strip())
    git(repo, 'remote', 'add', 'origin', REMOTE_URLS[remote_name])
    git(repo, 'config', 'push.default', 'simple')
    if remote_name in DESCRIPTIONS:
        git(repo, 'config', 'gitweb.description', DESCRIPTIONS[remote_name])
        write(repo, '.git/description', DESCRIPTIONS[remote_name] + '\n')


def finish(repo, source_sha, commit_map, initial_files, spec):
    common_ignore = git(SOURCE, 'show', source_sha + ':.gitignore').decode()
    if repo.name == 'news-trace':
        common_ignore += '\n' + (repo / '.gitignore').read_text()
    write(repo, '.gitignore', common_ignore)
    # Keep the existing MIT grant for imported original work in every repository.
    # Making a repository private does not revoke that earlier license.
    write(repo, 'LICENSE', git(SOURCE, 'show', source_sha + ':LICENSE').decode())
    manifest = {'source_repository': 'AnthemK/Prompt-to-Play', 'source_commit': source_sha,
                'target_repository': 'AnthemK/' + repo.name,
                'visibility_required': VISIBILITY[repo.name],
                'path_mapping': [{'from': old, 'to': new or './'} for old, new in spec],
                'history': commit_map, 'verified_imported_files': initial_files}
    write(repo, 'docs/migration/commit-map.json',
          json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    write(repo, 'MIGRATION.md', '# 仓库拆分记录\n\n'
          '本仓库从 `AnthemK/Prompt-to-Play` 按目录提取。原提交作者、时间和说明已保留；'
          '目录变化会改变提交哈希，对应关系见 [迁移映射](docs/migration/commit-map.json)。\n\n'
          '要求的 GitHub 可见性：**' + VISIBILITY[repo.name] + '**。'
          '本地 origin 地址只是配置，不表示远端仓库已创建或内容已上传。\n\n'
          '仅导入 Git 跟踪内容；论坛 `.data/`、照片、虚拟环境和小说本地实验仍在原目录，'
          '未删除或上传。确认目标目录与远端后，再转移这些本地数据并重建依赖。\n\n'
          '沿用原仓库 MIT 许可；第三方参考文本、网页及素材仍遵循各自权利声明。'
          '设为私有不会撤销此前已授予的许可。\n')
    if repo.name == 'vibe-kit':
        write(repo, 'README.md', '# Vibe Kit\n\n'
              '用自然语言开发的实用小工具集合。每个工具独立运行。\n\n'
              '| 工具 | 用途 |\n| --- | --- |\n'
              '| [拼豆图转换器](bead-pattern-converter/README.md) | 图片转拼豆图纸与材料表 |\n'
              '| [照片转 JPG](photo-to-jpg/README.md) | 本地批量转换、压缩照片 |\n'
              '| [论坛任务工具](forum-task-runner/README.md) | 本地论坛任务与调度 |\n\n'
              '各工具的依赖、启动命令和检查见对应 README。论坛账号、密钥与登录态只保存在'
              '本地 `.data/`，照片输入输出目录不进 Git。\n\n'
              '[环境重建](RELOCATION.md) · [拆分与历史说明](MIGRATION.md) · [MIT License](LICENSE)\n')
        write(repo, 'RELOCATION.md', '# 工具目录与环境重建\n\n'
              '以下命令均在对应工具目录运行。Python、Node.js 和浏览器由系统提供。\n\n'
              '| 工具 | 安装与检查 |\n| --- | --- |\n'
              '| `bead-pattern-converter/` | `npm install`；`npm test`；`python3 launcher.py` |\n'
              '| `photo-to-jpg/` | `python3 -m venv .venv`；`.venv/bin/python -m pip install -r requirements.txt`；`.venv/bin/python -m unittest -v` |\n'
              '| `forum-task-runner/` | Node.js 24+；`npm ci`；`npm run browser:install`；`npm test`；`npm start` |\n\n'
              '复制论坛 `.data/` 前停止旧服务；确认新位置登录数据与任务正常后再恢复调度。'
              '自启动文件包含安装位置，必须先撤销旧注册，再在最终位置重新安装。'
              '照片和论坛私有数据不会随 Git 克隆；不要把虚拟环境直接搬到新路径。\n')
        p = repo / 'bead-pattern-converter/README.md'
        p.write_text(p.read_text().replace('../../RELOCATION.md', '../RELOCATION.md'))
    elif repo.name == 'imagined-worlds':
        p = repo / 'README.md'
        p.write_text(p.read_text().replace('# Novel Workspace', '# Imagined Worlds', 1) +
                     '\n## 独立仓库\n\n本仓库设为 Private，集中保存小说、世界观与创作流程。'
                     '目录原样从 `Novel/` 提升至根目录。'
                     '本地实验与缓存不随 Git 克隆；第三方参考作品的权利归原作者。\n\n'
                     '[拆分与历史说明](MIGRATION.md) · [License](LICENSE)\n')
    elif repo.name == 'news-trace':
        with (repo / 'README.md').open('a') as f:
            f.write('\n独立仓库可见性为 Private。'
                    '[拆分与历史说明](MIGRATION.md) · [License](LICENSE)。\n')
    git(repo, 'add', '--all')
    if repo.name == 'vibe-kit':
        subprocess.run(['python3', 'forum-task-runner/scripts/privacy-check.py'],
                       cwd=repo, check=True)
    git(repo, 'commit', '-m', 'Prepare independent ' + repo.name + ' repository')
    if repo.name == 'vibe-kit':
        subprocess.run(['python3', 'scripts/install-privacy-hooks.py'],
                       cwd=repo / 'forum-task-runner', check=True)
        subprocess.run(['python3', 'forum-task-runner/scripts/privacy-check.py', '--history'],
                       cwd=repo, check=True)
    git(repo, 'fsck', '--full', '--no-dangling', stderr=subprocess.STDOUT)
    return manifest


def prepare_games(output, source_sha):
    """Keep the original history intact and prepare its games-only next commit."""
    repo = output / 'prompt-to-play'
    subprocess.run(['git', 'clone', '--no-hardlinks', '--single-branch', '--branch',
                    'main', str(SOURCE), str(repo)], check=True)
    git(repo, 'remote', 'remove', 'origin')
    configure(repo, 'Prompt-to-Play')
    git(repo, 'rm', '-r', '--', 'Novel', 'vibe-kit', 'photo-to-jpg',
        'forum-task-runner', 'news-trace')
    write(repo, 'README.md', '# Prompt to Play\n\n'
          '以自然语言驱动开发的小游戏、文字冒险与桌面宠物项目。\n\n'
          '| 项目 | 说明 |\n| --- | --- |\n'
          '| [Snake](Snake/README.md) | 浏览器贪吃蛇 |\n'
          '| [轻量跑团模拟器](lite-trpg-sim/README.md) | 单机文字冒险与故事包 |\n'
          '| [Codex 桌面宠物](codex-pet/README.md) | 宠物素材、精灵图与制作记录 |\n'
          '| [共享经验](Skills/README.md) | 项目开发与文档维护经验 |\n\n'
          '从各项目 README 开始运行。原有 Git 历史完整保留，新增提交仅调整当前目录。\n\n'
          '小工具已拆至 `AnthemK/vibe-kit`；小说与设定拆至私有 `AnthemK/imagined-worlds`；'
          '新闻研究拆至私有 `AnthemK/news-trace`。这些名称不代表远端已创建或同步。\n\n'
          '[搬迁说明](RELOCATION.md) · [拆分说明](MIGRATION.md) · [MIT License](LICENSE)\n')
    write(repo, 'RELOCATION.md', '# 游戏与宠物项目搬迁\n\n'
          '完整复制本仓库后，从各项目 README 运行入口。Python、浏览器、Codex 等程序由系统提供。\n\n'
          '保留 `codex-pet/runs/` 的正式素材与验证记录；归档路径相对于所属运行目录。'
          '已安装宠物位于 Codex 用户目录，不随本仓库自动迁移。\n\n'
          '跑团启动器根据脚本位置定位项目；依赖与启动方式见'
          ' [跑团说明](lite-trpg-sim/README.md)。Snake 按'
          ' [说明](Snake/README.md) 启动本地 HTTP 服务。\n\n'
          '论坛账号数据、图片工具虚拟环境与工具自启动已由 `vibe-kit` 管理；'
          '本仓库不再负责这些工具的环境配置。\n')
    write(repo, 'MIGRATION.md', '# 四仓库拆分\n\n'
          '本仓库沿用原完整历史，基线提交为 `' + source_sha + '`。'
          '此次提交移出工具、小说和新闻目录；游戏、跑团、宠物与共享经验继续保留。\n\n'
          '旧历史仍包含移出的文件；私有新仓库不会收回原公开历史中的内容。'
          '三个新仓库按目录提取相关提交，保留作者、时间和说明，并各自保存哈希映射。\n\n'
          '本副本是拆分预备结果，配置 origin 不代表 GitHub 已更新。'
          '原工作目录及其未跟踪数据保持不变，远端验证成功前不删除。\n')
    git(repo, 'add', '--all')
    git(repo, 'commit', '-m', 'Split tools, writing and news into independent repositories')
    if not git(repo, 'merge-base', '--is-ancestor', source_sha, 'HEAD') == b'':
        raise RuntimeError('Original history was not retained')
    git(repo, 'fsck', '--full', '--no-dangling', stderr=subprocess.STDOUT)
    return {'repository': 'prompt-to-play', 'history': 'original commits retained',
            'head': git(repo, 'rev-parse', 'HEAD').decode().strip(),
            'required_visibility': 'public'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=SOURCE / '.repository-split')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise SystemExit('Output already exists; refusing to overwrite: ' + str(output))
    source_sha = git(SOURCE, 'rev-parse', 'HEAD').decode().strip()
    if git(SOURCE, 'rev-parse', 'main').decode().strip() != source_sha:
        raise SystemExit('Source HEAD must match main')
    output.mkdir(parents=True)
    summaries = []
    for name, spec in SPECS.items():
        repo = output / name
        repo.mkdir()
        commit_map, initial_files = extract(repo, spec, source_sha, output)
        configure(repo, name)
        manifest = finish(repo, source_sha, commit_map, initial_files, spec)
        summaries.append({'repository': name, 'source_commits': len(commit_map),
                          'source_files': initial_files, 'head': git(repo, 'rev-parse', 'HEAD').decode().strip(),
                          'required_visibility': manifest['visibility_required']})
        print(name, len(commit_map), 'historical commits;', initial_files, 'files', flush=True)
    summaries.insert(0, prepare_games(output, source_sha))
    write(output, 'status.json', json.dumps({'source_commit': source_sha,
          'stage': 'local preparation; no push performed',
          'source_history_and_project_data_unchanged': True,
          'repositories': summaries}, indent=2) + '\n')
    print('Prepared local repositories:', output)


if __name__ == '__main__':
    main()
