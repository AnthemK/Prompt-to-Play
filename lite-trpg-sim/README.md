# Lite TRPG Simulator

A local, single-player text adventure and lightweight tabletop RPG simulator. Choose a story, create a character, make decisions, roll checks, and follow the consequences toward different endings.

## Quick Start

You need Python 3 and a browser. From the repository root:

```sh
cd lite-trpg-sim
python3 launcher.py
```

On macOS, you can also double-click `launch_game.command` inside `lite-trpg-sim/`.
The launcher starts the backend and frontend servers and opens the game at <http://localhost:5173/index.html>.
Keep the terminal open while playing.

To begin, select a story, enter a character name, choose a profession, and click `开始冒险` (Start Adventure). Read each scene and choose actions to advance.
The interface and built-in stories currently use Chinese text.

## Included Stories

| Story | What to expect |
| --- | --- |
| `灰织边陲：腐月下的誓言` | Dark fantasy, a frontier village, cults, tombs, corruption, and survival |
| `提瓦特：潮汐下的无名星灯` | Investigation, infiltration, ruins, and character encounters in Teyvat |
| `Demo: 灰烬哨站的封匣` | A short night mission demonstrating the engine's mechanics, with a demo-only cheat profession for quick review |

The demo covers skill checks, timed statuses, status-gated actions, and status-dependent difficulty. An optional opening sequence tests four combinations of attributes and skills.
Each story supports character creation, branching checks, resource and inventory changes, and multiple outcomes.

## Rules at a Glance

Characters have five base attributes: Strength (`力量`), Agility (`敏捷`), Insight (`洞察`), Will (`意志`), and Negotiation (`交涉`). Some stories add skills. Professions determine starting attributes, skills, items, and selected bonuses.

Checks use:

```text
d20 + modifiers >= difficulty
```

Modifiers can come from attributes, skills, profession traits, items, statuses, and scene conditions. The interface displays rolls, total modifiers, and the outcome.

Health, shields, corruption, and currency affect survival and available choices. Stories may rename resources to fit their setting. Damage can interact with shields, resistance, and vulnerability; some statuses expire after a set number of turns.

Encounters cover combat, infiltration, pursuit, negotiation, and delaying actions. Problems often have multiple solutions, and failure can change the story rather than simply stop progress.

## Saves and Continuation

- Five manual save slots and an autosave.
- Save import and export.
- Resume recent progress after refreshing the page.
- Save results appear in the slot status area; action failures appear below the actions.
- Invalid imports report file or save-structure problems.

Use separate manual slots to explore branching routes.

## Troubleshooting

If the page reports `检测到错误启动方式` (Incorrect launch method), refresh it once. If the warning persists, include the displayed `protocol` and `href` when reporting the problem. Start through the launcher rather than opening the frontend as a `file://` page.

The launcher uses cache-control headers and a fresh launch query parameter to reduce stale-page issues in Safari. Closing the terminal stops the local services needed by the game.

## Further Reading

- [Technical overview](docs/TECHNICAL_OVERVIEW.md)
- [Story author guide](backend/stories/README.md)
- [Demo walkthrough](backend/stories/demo/WALKTHROUGH.md)
- [Development handoff](MEMORY.md)
- [Roadmap](TODO.md)
- [Launcher icons](assets/icons/README.md)

The current playable prototype is maintained as the V2.0 baseline: multiple stories, checks, encounters, statuses, items, saves, and endings. New settings can be added as story packs without rebuilding the frontend.
