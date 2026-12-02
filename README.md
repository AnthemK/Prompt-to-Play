# Prompt to Play

以自然语言驱动开发的小游戏、文字冒险和宠物素材项目。

| 项目 | 内容与入口 |
| --- | --- |
| [Snake](Snake/README.md) | 无构建依赖的浏览器贪吃蛇 |
| [轻量跑团模拟器](lite-trpg-sim/README.md) | 本地文字冒险、故事包与存档 |
| [Codex 宠物素材](codex-pet/README.md) | 精灵图、设计素材和验证记录 |
| [共享经验](Skills/README.md) | 可复用的开发与文档维护经验 |

运行要求和启动命令见各子项目 README。命令中的相对路径以各文档标明的执行目录为准。

## 其他独立项目

- [Vibe Kit](https://github.com/AnthemK/vibe-kit)：拼豆、图片转换与论坛工具。
- [Imagined Worlds](https://github.com/AnthemK/imagined-worlds)：小说、世界设定和创作流程。
- [NewsTrace](https://github.com/AnthemK/news-trace)：新闻追踪、研究与简报。

上述内容已从本工作区移出，后续在各自仓库维护。
清理前的 Git 跟踪内容保存在 [归档标签](https://github.com/AnthemK/Prompt-to-Play/tree/archive/full-original-before-cleanup-2026-12-02)；该快照已包含拆分说明，但尚未删除旧目录，不包含未跟踪或被忽略的本地数据。

## 历史隐私检查

[scripts/privacy-check.py](scripts/privacy-check.py) 检查原 `forum-task-runner/` 的 Git 内容，不覆盖整个仓库。
在本仓库根目录执行 `python3 scripts/privacy-check.py --history` 可扫描其历史。
本机提交与推送钩子已接入此脚本；钩子不会随克隆自动安装。

本仓库采用 [MIT License](LICENSE)，第三方素材遵循各自的权利声明。
