# Snake Game

使用原生 HTML、CSS 和 JavaScript 实现的贪吃蛇，无第三方依赖和构建步骤。

## 启动

需要 Python 3 和浏览器。从仓库根目录执行：

```sh
cd Snake
python3 -m http.server 8765 --bind 127.0.0.1
```

打开 <http://127.0.0.1:8765/index.html>，结束时在终端按 `Ctrl+C`。
也可直接打开 `index.html`，本地 HTTP 服务更适合开发与检查。

## 操作

- 方向键或 WASD 移动，不能直接反向掉头。
- P 或 Pause/Continue 按钮暂停、继续。
- 吃到食物增长并得 1 分，撞墙或自身结束。
- Restart 开始新一局，不清空最高分。
- Difficulty 调整速度；Theme 切换草地、夜色和日落主题。
- Sound 开关控制吃食物、暂停和结束音效；浏览器可能需要先进行一次用户交互才能播放声音。

最高分、主题和音效偏好通过浏览器 `localStorage` 保存；清除站点数据会清除这些记录。

## 维护

[index.html](index.html) 定义页面，[style.css](style.css) 定义样式，[game.js](game.js) 实现游戏逻辑，[assets/](assets/) 保存 SVG 素材。
开发状态、实现细节与回归检查见 [Memory.md](Memory.md)。
