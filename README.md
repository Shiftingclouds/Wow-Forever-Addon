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
| `/fc helper reset` | Puts the helper panel back beside the profession window after you dragged it away. |
| `/fc dungeon` | Turns the dungeon guide off or on. |
| `/fc copy` | Makes a right-click on a name copy its Wowhead address at once, instead of showing it in a box. |
| `/fc settings` | Opens the Settings page: theme, size, and the options above as buttons. |
| `/fc theme <name>` | Changes the theme: `glass`, `warcraft`, `slate`, `arcane` or `contrast`. |
| `/fc help` | Lists these commands in chat. |

`Settings`, at the bottom of the menu, has all of this as buttons. A theme or size takes effect the moment you click it.

Shift-click an item's name to put its link in the chat box you are typing in. Right-click any name for its Wowhead address.

Nothing is on screen until you open it, and it prints in chat only in reply to something you did: a `/fc` command, or a click on `Show on map` that could not place or show a pin.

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

Rebuild the data pack. This reads the game tables and ForeverDB (cached downloads under `.cache/` are used when present, and `--offline` insists on them), then writes `ForeverCompendium_Data`, `content/sources.json` and `build/report.md`. It then loads the new data and measures how long it takes to load and how much memory it uses, and exits with an error when either is over its limit:

```
.venv\Scripts\python.exe -m fc_tools.build
```

Rewrite the small test data files (each command writes only that file, not the addon data):

```
.venv\Scripts\python.exe -m fc_tools.build --fixture tests/fixtures/data_small.lua --spells 2331,2329,2963,2387,3275,7418
.venv\Scripts\python.exe -m fc_tools.build --fixture tests/fixtures/data_learn.lua --spells 7183,2329,2331,1250788,1250789
```

`data_learn.lua` holds five real Alchemy recipes for the levelling path's learning rule: 7183 Elixir of Minor Defense (learned with the profession), 2329 Elixir of Minor Strength and 2331 Minor Mana Potion (trainer, skill 15 and 25), 1250788 Minor Mageblood Elixir (only from a drop, skill 25) and 1250789 Lesser Mageblood Elixir (only from a vendor, skill 75). By materials alone the two Mageblood recipes would be the cheapest pick at skill 25 and 75.

Measure the built data on its own: how long it takes to load and how much memory it uses (optionally give a folder; the default is `ForeverCompendium_Data`):

```
.venv\Scripts\python.exe -m fc_tools.measure
```

Copy both addon folders into the game. The default target is `C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns`; to use another AddOns folder, set `FC_ADDONS_DIR` first (PowerShell: `$env:FC_ADDONS_DIR = "D:\path\AddOns"`):

```
.venv\Scripts\python.exe -m fc_tools.deploy
```

The addon is two folders: `ForeverCompendium` (the code) and `ForeverCompendium_Data` (the generated data, loaded on demand). The design is in `docs/superpowers/specs/`.

### How the levelling path is chosen

`Core/Path.lua` plans the whole path at once: the cheapest way from the character's skill to the end, where changing recipe costs something, so it stays with one recipe over a stretch of skill and never returns to one it left. What a material is worth comes from `Prices.Estimate`: a vendor's price; else the cheaper of its auction price (with Auctionator) and what its own materials are worth; else four times what a vendor pays for it. A material the profession makes for itself (bolts) is free while each craft is certain to give a point. Each extra kind of material adds a quarter, and a recipe needing another crafting profession's product with no auction price is a last resort.

### The look

There are five themes: Black Glass (the base), Warcraft Dark, Slate, Arcane and High Contrast. A theme is a list of the colours it changes, in `UI/Theme.lua` and `design/tokens.json` (a test checks they match and that each theme is readable). Colours are only ever set through `Widgets.TextColor`, `Widgets.VertexColor` and `Widgets.LineColor`, by name: that is what lets a theme change repaint everything already on screen. A test fails if a colour is set any other way.

The look is "black glass": solid black panels in a metal rim, rounded cards, red and green count tags. Its rules are in `DESIGN_MEMORY.md`, and `design/mockups/chosen-look.html` shows the target in a browser. Colours, sizes and image names live in `design/tokens.json`, mirrored by `ForeverCompendium/UI/Theme.lua`; change both together.

The small images for rounded corners and the rim are drawn by a script into `ForeverCompendium/Art`. After changing a radius or the rim colours, draw them again:

```
.venv\Scripts\python.exe -m fc_tools.art
```

## Where the data comes from

Wowhead is linked to from pages, never copied.

- **The game's own tables**, read through [wago.tools](https://wago.tools/db2): Blizzard Entertainment game data for recipes, skill levels, materials, products and item names.
- **ForeverDB** ([forever-db](https://github.com/foreverfraddons/forever-db)), GPL-3.0: vendors, drops, skinning, gathering nodes, creature and zone places, trainers and maps. It merges several open databases; their licences are listed in `ForeverCompendium_Data/LICENSE-DATA.txt`, with the licence texts shipped alongside it.
- **What's Training** (MIT licence): which skill is needed to learn a recipe, and how it is learned. The licence is in `ForeverCompendium_Data/LICENSE-WhatsTraining.txt`.

Every data file is stamped with the game build it was checked against (shown in the window's footer). The full record of sources is `content/sources.json`.

## Credits and licence

- The minimap button is adapted from Forever Dungeon Routes by Checkov23 (MIT licence). Its licence is in `ForeverCompendium/LICENSES/ForeverDungeonRoutes-MIT.txt`.
- The dungeon routes, boss stops and notes, room names, floors and entrances come from Forever Dungeon Routes by Checkov23 (MIT licence). Its data files are kept unchanged in `vendor/forever-dungeon-routes`, and the data addon ships its licence as `LICENSE-ForeverDungeonRoutes.txt`. Its hand-drawn maps of the new Forever dungeons are not used; they belong to their artist.
- Flight points and which connect come from the game's own tables (TaxiNodes, TaxiPath) by way of wago.tools. The boats and zeppelins of WoW: Forever, with their docks, come from OpenMap's places table (MIT licence), which its authors generate from the game's tables; the file is kept unchanged in `vendor/openmap`, and the data addon ships the licence as `LICENSE-OpenMap.txt`. Which faction a transport serves is our own judgement (`side_of` in `tools/fc_tools/travel.py`).
- Showing the player's position on a dungeon map uses the game's own position layer (`UnitPositionFrame`), a technique seen in OpenMap (MIT licence). No code was copied.
- The fonts are Encode Sans Condensed and Encode Sans Semi Condensed by The Encode Project Authors, used unchanged under the SIL Open Font Licence 1.1. The licence is in `ForeverCompendium/Fonts/OFL.txt`.
- Forever Compendium itself is licensed under GPL-3.0 (see `LICENSE`; the addon folder ships the same text as `ForeverCompendium/LICENSE.txt`).
