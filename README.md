# Forever Compendium

An in-game reference for World of Warcraft: Forever that reads like a wiki. You open it when you are stuck, and it shows what to make, what materials it needs, how many you have, and where to get the rest. Every item, creature, zone, recipe and profession name on a page is a link to its own page.

The Compendium covers crafting, profession levelling, items, creatures, zones, travel routes and dungeon guides. It also has a helper beside the profession window and a guide for the current dungeon. See [Creative direction](CREATIVE_DIRECTION.md) for the design and the next priorities.

## Getting around

The [winged sapphire book](design/mockups/FieldGuide.png) opens the Compendium from the minimap. **Settings → Painted artwork** switches between illustrated and outline icons. High Contrast always uses outlines and preserves your preference for other themes. The open book on Suggested changes from a landscape to a [dungeon gate](design/mockups/DungeonTome.png) inside a recognized dungeon. Both illustrations are decorative. Use the map buttons for directions.

On the [Professions page](design/mockups/Professions.png), select any part of a card to open the profession. Learned skills come first and show progress towards their trained maximum. Counts on other crafting cards include all recipes for that profession in the installed pack.

Open `/fc` and choose **Suggested**. When you have no pinned recipe, the top card shows up to three local materials. Click a name to see its item page, **Nearby farms** to see local sites, or **Zone guide** to explore the area. Inside a supported dungeon, this card offers **Dungeon map** and **I'm lost**. A pinned batch always takes the top spot. Each profession bar shows your current skill relative to its trained maximum.

Type at least two characters in the search box. Choose **Items** or **Recipes** to tell a finished item from the instructions for making it. You can also narrow the results to professions, creatures, zones or dungeons. A new search starts on **All**. Use the **×** to clear a search and return from the results. **Back** returns from a result to your selected category.

## Farms & gold

Try `/fc farm linen` for cloth or `/fc farm tirisfal` for local leads. An item page also has **Compare farming spots** when the material has mapped sources.

| View | How to use it |
| --- | --- |
| Farm sites | Choose **Drops**, **Herbs**, **Mining**, **Skinning** or **Fishing** directly. **This zone** limits the results to your current map. **My level & skills** checks the listed gathering skill and allows a creature up to two levels above you, or a gathering zone starting within that range. Skinning still depends on the beast's level. |
| Sell materials | Run an Auctionator scan on your realm, then type `/fc gold`. Compare one suggested site per material by its asking price per unit. Choose **In bags** to sort by the value of the quantity you have. |
| Craft margins | Compare the output of one known craft with the cost of all its materials at auction. **Ready in bags** requires enough for one craft. Open **Recipe** to plan a batch. |
| My list | **Save** follows a material across zones. The list also includes the farmable materials missing from your bags for your pinned batch. |
| My runs | At a spot, click **Start run** for the material you want to track. **Finish** saves the starting location, duration and net change in your bags. Each character keeps the latest 20 completed runs. **Pin start** marks a saved starting point. Finish before reloading the UI or logging out. |

**Reset** clears all filters in the current view. The **×** in the filter box clears just the search text and any exact item selection.

**Map pin** marks a recorded point with TomTom or a native map pin. For sites with several points, **Pin 1/3** means the next click will mark the first of three spots. The confirmation above the list shows the coordinates you just pinned. The row advances only after a successful pin. Respawns and availability can change.

**Recent loot (4 wk)** shows sources with player reports in the four weeks ending on the displayed ForeverDB date. The counts are items received and loots recorded for the creature or node across zones. A report about a copper vein applies to that node type. It cannot confirm a particular vein was active recently. The wider list also uses historical sources. Locations refresh with the data pack.

**Prices** come from Auctionator. A scan or shopping search can refresh the list while it is open. **Refresh** rereads the local data. **Check AH** starts an exact search at the open auction house. For crafts, it searches the output and all materials. Only prices at most two calendar days old qualify. Craft margins count owned supplies at replacement cost and exclude missing quotes, bound products and nonpositive margins. Asking prices can differ from actual sale prices. The estimates exclude fees and deposits.

After a minute, a positive bag change gives an hourly rate. The gold estimate uses a fresh asking price for that one material. Moving items to or from a bank, trading and crafting also affect your bag count. Compare runs with similar lengths and avoid transfers while timing.

## Find your way back in a dungeon

Choose **I'm lost** on the small dungeon guide, or type `/fc lost` to bring a dismissed guide back during a run. The guide shows the last kill WoW confirmed and the last room it recognized. A name becomes **Last room** after 90 seconds or when the game stops reporting a recognized room. Manually pressing **Done, next step** advances your checklist without inventing a confirmed kill.

1. Use the arrows or click a numbered marker to find a place you recognize. The highlighted number identifies the landmark. Only the game draws a live position marker.
2. Choose **I'm here**. This sets a route starting point. Your boss checklist and current goal stay intact.
3. In Ruins of Lordaeron, Shadowfang Keep and Deadmines, the bright section of a recorded route leads toward the goal when the landmarks can be matched to that route. **Next map** steps through intermediate floors. A recognized floor name can advance the map automatically when it occurs only once along the route.
4. Choose **Resume** to return to the ordinary guide. In other dungeons, compare the landmark and goal maps using the route information available. Some floors have only a name and a map.

In Shadowfang Keep, try this after Odo. The route to Fenrus passes through the Vacant Den even though there is no boss to tick off there. In Ruins of Lordaeron, the fireplace in the burned-out house and the red-eyed statue are separate landmarks. Read their notes before approaching or interacting.

## Plan a batch

Open a recipe, use **−** and **+** to set how many times you want to craft it, then choose **Pin** and **View plan**. Shift-click changes the count by five. The ingredient totals, output and estimated cost cover the whole batch.

The plan stays at the top of **Suggested**. Its bar counts how many material types you have enough of in your bags. It checks your bank and, when Syndicator has inventory data, other characters before suggesting a supplier. **How to make** opens a component recipe at the quantity needed. **Show on map** marks a recorded vendor. Click the pinned recipe title to return to the full list.

The pin tracks supplies for a fixed batch. It stays in place until you unpin it or choose a different recipe. Spending materials changes the counts. Making items does not reduce the batch size automatically.

When you open the matching profession, the helper starts on **Pinned batch**. Switch to **Skill path** to see the levelling recommendation without losing the batch. **View plan** opens Suggested. **Farm sites** takes you straight to a missing material with mapped sources. **?** shows every ingredient for the selected goal.

**Craft batch** appears only when you know the recipe, have the full batch in your bags and the game supports crafting it from the helper. A click rechecks the profession, recipe, count and bags. The number on the button is the number of crafts. A craft that yields three items produces twelve when you click **Craft batch (4)**. Apply enchantments from the profession window.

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
| `/fc farm [words]` | Finds recorded farming locations by material, source or zone. |
| `/fc gold` | Opens the material market and craft margin views. |
| `/fc minimap` | Hides or shows the minimap button. |
| `/fc helper` | Turns the profession helper panel off or on. |
| `/fc helper reset` | Puts the helper panel back beside the profession window after you dragged it away. |
| `/fc dungeon` | Turns the dungeon guide off or on. |
| `/fc lost` | Opens the landmark guide inside a supported dungeon. |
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

To update the locations and loot samples, run the following command from the development checkout with its cached game tables. It retrieves the numbered ForeverDB chunks and licences, verifies the Git blob IDs and rebuilds the data pack. Deploy both folders after testing. The December 14 preview uses [ForeverDB 2026.12.14.246](https://github.com/foreverfraddons/forever-db/commit/8d1ab530b6197231cec106b219c85e99a9b85d10). Game tables have a separate build number.

```
.venv\Scripts\python.exe -m fc_tools.build --refresh-foreverdb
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
.venv\Scripts\python.exe -m fc_tools.symbols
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
