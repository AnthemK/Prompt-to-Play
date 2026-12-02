# Snake Game

A classic snake game built with plain HTML, CSS, and JavaScript. No third-party dependencies or build step are required.

## Run

You need Python 3 and a browser. From the repository root:

```sh
cd Snake
python3 -m http.server 8765 --bind 127.0.0.1
```

Open <http://127.0.0.1:8765/index.html>. Press `Ctrl+C` in the terminal to stop the server.
You can also open `index.html` directly; a local HTTP server is preferable for development and review.

## Controls

- Move with the arrow keys or WASD. Immediate reversal is disabled.
- Press P or use Pause/Continue to pause and resume.
- Eat food to grow and score one point. Hitting a wall or yourself ends the game.
- Restart begins a new round without clearing the best score.
- Difficulty changes the speed; Theme selects Meadow, Midnight, or Sunset.
- Sound toggles food, pause, and game-over effects. The browser may require an initial user interaction before playing audio.

The best score, theme, and sound preference are stored in browser `localStorage`. Clearing site data removes these records.

## Maintenance

[index.html](index.html) defines the page, [style.css](style.css) defines its appearance, [game.js](game.js) implements the game, and [assets/](assets/) contains SVG artwork.
See [Memory.md](Memory.md) for development status, implementation details, and regression checks.
