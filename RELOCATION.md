# 项目搬迁指南

本指南中的目录均相对于 `prompt-to-play/`；各子项目命令须在对应子目录执行。项目可以移动，Python、Node.js、浏览器与 Codex 等系统程序仍由新环境提供。

## 搬迁前

1. 停止论坛后台服务和其他本地开发服务，确认没有进程正在写入数据库。手动启动的服务在原终端按 Ctrl+C 停止。
2. 如安装过论坛自启动，在 `forum-task-runner/` 执行 `npm run autostart:remove`。自启动注册文件位于操作系统用户目录，包含安装时的路径，移动后必须重新安装。
3. 完整复制文件夹，包括隐藏的 `.git/` 和 `.data/`。先保留旧副本，待新位置验证成功后再处置。
4. 不要将整个文件夹作为公开附件。GitHub 仅保存 Git 跟踪内容，不保存被忽略的私有数据。

## 必须保留的数据

- `forum-task-runner/.data/`：账号数据库、登录态、密钥与备份，必须一起保留；不得公开上传。不要在服务写入时复制 SQLite 文件。
- `photo-to-jpg/input/`、`output/`：用户图片；仍被 Git 忽略。
- `news-trace/memory/`、`topics/`、`editions/`、`diagnostics/`：项目记忆、成果与证据。
- `codex-pet/runs/`：素材和 QA 档案。JSON 本地资源路径以所属运行目录为基准。已安装宠物另存于 Codex 用户目录，搬项目不等于重新安装宠物。

## 新位置安装与验证

安装 Python 3.10+、Node.js 24+ 与 npm。它们是外部程序，不随仓库打包。以下命令分别在对应子目录执行。

| 子项目 | 安装和运行检查 |
| --- | --- |
| `photo-to-jpg/` | `python3 -m venv .venv`；`.venv/bin/python -m pip install -r requirements.txt`；`.venv/bin/python -m unittest -v`；`.venv/bin/python app.py` |
| `vibe-kit/bead-pattern-converter/` | `npm install`；`npm test`；`python3 launcher.py`。真实图片烟雾测试依赖 npm 安装的 `sharp`，见项目 README。 |
| `forum-task-runner/` | `npm ci`；`npm run browser:install`；`npm test`；`npm start`。也可使用已安装的 Edge；自动化浏览器在 `.browsers/`。 |
| `news-trace/` | Python 标准库；`python3 -B -m unittest discover -s tests -q`；`python3 -B scripts/check_layout.py`；`python3 -B scripts/validate_state.py`。 |
| `lite-trpg-sim/` | 依照其 README 使用 Python 启动器；入口通过脚本位置定位项目。 |
| `Snake/` | 按 README 在该目录启动本地 HTTP 服务。 |

Windows 的虚拟环境 Python 位于 `.venv\Scripts\python.exe`。非 macOS 图片界面需安装 Tkinter。

旧的 `photo-to-jpg/.venv` 已在搬迁整理中移除，Python 缓存也已清理。虚拟环境可能记录旧位置，应在新位置重建。Node 依赖若跨系统或 CPU 架构，也应重新安装。

论坛工具首次运行前确认旧服务已经停止。验证登录数据能读取后，若需要自启动，执行 `npm run autostart:mac`。禁止同时启动旧、新两份调度服务。新机器重新克隆时运行 `python3 scripts/install-privacy-hooks.py` 安装隐私钩子；完整复制 `.git/` 时现有钩子可动态定位新目录。

## 路径与历史记录

内部 Markdown 链接相对所在文档解析。宠物归档内本地资源相对其 `runs/<run-id>/` 解析；历史临时生成来源改用已保存的项目副本。Codex 安装目录使用环境变量约定，系统浏览器路径是外部程序定位。

网上保存的参考 HTML 可能继续加载原站资源；原站 URL、页面路由和系统临时目录不是本地项目链接，不应机械改写。历史快照和交付包保留内容与哈希，不因搬迁重生成。依赖安装和真实网站访问需要网络。

## 完成判断

2026-12-02 搬迁前复核：已撤销旧论坛自启动，进程检查未发现论坛后台；账号数据保留。无私有数据的异地副本通过 NewsTrace 32 项测试、拼豆 6 项回归和跑团启动器参数检查。GitHub 副本不包含《观花》的本地实验和缓存目录，README 已注明。图片工具 3 项测试在删除旧虚拟环境前通过。

尚待新位置验证：`sharp` 在线安装因 registry 连接重置失败，离线缓存也不齐，因此真实图片烟雾测试未通过本轮验证。网络恢复后执行 `npm install` 再按工具 README 运行烟雾测试；核心回归不依赖 sharp。未重新运行真实账号任务，也未改写历史交付物。

在新位置验证各工具入口、论坛登录态、图片转换和文档链接；检查 `git status` 与远端分支。验证通过后再清理旧副本。Git 同步不能证明本地私有数据库和图片已复制完整，需单独核对。
