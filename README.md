# Forever Compendium

An in-game reference for World of Warcraft: Forever that reads like a wiki. You open it when you are stuck, and it shows what to make, what materials it needs, how many you have, and where to get the rest. Every item, creature, zone, recipe and profession name on a page is a link to its own page.

**Covered today:** crafting and professions (recipes, materials, levelling paths, trainers), wiki pages for items, creatures and zones, a "You are here" strip with suggestions, map pins, and a helper panel beside the game's profession window.

**Planned next, not built yet:** travel routes (flight paths, boats, portals), the craft-request alert and quick reply, and dungeons.

## For players

Open it with any of these:

- type `/fc`
- click the minimap button
- press the key you give it under Options, Keybindings, AddOns, `Open or close the Compendium`

The `/fc` commands:

| Command | What it does |
| --- | --- |
| `/fc` | Opens or closes the window. |
| `/fc <words>` | Opens the search results for those words, for example `/fc linen`. |
| `/fc minimap` | Hides or shows the minimap button. |
| `/fc helper` | Turns the profession helper panel off or on. |

Nothing is on screen until you open it, and it prints in chat only when you type a `/fc` command.

To check that everything works in the game, follow the list in [docs/checklists/project-1-acceptance.md](docs/checklists/project-1-acceptance.md).

## For builders

Setup (Windows):

```
uv venv --python 3.14 .venv
uv pip install --python .venv\Scripts\python.exe -e . pytest
```

Run the tests:

```
.venv\Scripts\python.exe -m pytest -q
```

Rebuild the data pack. This reads the game tables and ForeverDB (cached downloads under `.cache/` are used when present, and `--offline` insists on them), then writes `ForeverCompendium_Data`, `content/sources.json` and `build/report.md`. It exits with an error if the data is over its size limits:

```
.venv\Scripts\python.exe -m fc_tools.build
```

Rewrite the small test data file (this writes only that file, not the addon data):

```
.venv\Scripts\python.exe -m fc_tools.build --fixture tests/fixtures/data_small.lua --spells 2331,2329,2963,2387,3275,7418
```

Check the size of the built data on its own (optionally give a folder; the default is `ForeverCompendium_Data`):

```
.venv\Scripts\python.exe -m fc_tools.measure
```

Copy both addon folders into the game. The default target is `C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns`; to use another AddOns folder, set `FC_ADDONS_DIR` first (PowerShell: `$env:FC_ADDONS_DIR = "D:\path\AddOns"`):

```
.venv\Scripts\python.exe -m fc_tools.deploy
```

The addon is two folders: `ForeverCompendium` (the code) and `ForeverCompendium_Data` (the generated data, loaded on demand). The design is in `docs/superpowers/specs/`.

## Where the data comes from

Wowhead is linked to from pages, never copied.

- **The game's own tables**, read through [wago.tools](https://wago.tools/db2): Blizzard Entertainment game data for recipes, skill levels, materials, products and item names.
- **ForeverDB** ([forever-db](https://github.com/foreverfraddons/forever-db)), GPL-3.0: vendors, drops, skinning, gathering nodes, creature and zone places, trainers and maps. It merges several open databases; their licences are listed in `ForeverCompendium_Data/LICENSE-DATA.txt`, with the licence texts shipped alongside it.
- **What's Training** (MIT licence): which skill is needed to learn a recipe, and how it is learned. The licence is in `ForeverCompendium_Data/LICENSE-WhatsTraining.txt`.

Every data file is stamped with the game build it was checked against (shown in the window's footer). The full record of sources is `content/sources.json`.

## Credits and licence

- The minimap button is adapted from Forever Dungeon Routes by Checkov23 (MIT licence). Its licence is in `ForeverCompendium/LICENSES/ForeverDungeonRoutes-MIT.txt`.
- Forever Compendium itself is licensed under GPL-3.0 (see `LICENSE`).
