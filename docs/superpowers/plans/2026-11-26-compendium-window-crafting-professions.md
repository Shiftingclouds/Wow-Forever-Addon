# Forever Compendium, Project 1: Window, Crafting, Professions — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A WoW: Forever addon whose window shows, for any recipe or profession, what to make, what materials it needs, how many you have, and where to get the rest, with a "You are here" strip and a suggested row.

**Architecture:** Python build tools turn the game's own data tables (wago.tools) and ForeverDB's published files into a load-on-demand data addon. The main addon is split into game-free Lua modules (data access, sources, levelling path, suggestions) that are tested outside the game in a real Lua 5.1 runtime, one thin module that talks to the game, and a UI layer of page templates that only draw what the modules hand them.

**Tech Stack:** Lua 5.1 (WoW addon API, Mainline family, interface 16001). Python 3.14 via `uv`, `pytest`, `lupa` (its `lupa.lua51` runtime runs the addon's Lua in tests and loads ForeverDB's Lua files in the build). No third-party Lua libraries.

**Spec:** `docs/superpowers/specs/2026-11-26-forever-compendium-design.md`. Read "Owner's decision on existing addons" first; it overrides earlier sections where they differ.

## Global Constraints

- Addon interface number `16001`. Game build the data was checked against: `1.60.1.71139`. Game install: `C:\Program Files (x86)\World of Warcraft\_forever_`.
- Forever uses the Mainline (retail 12.1.5) addon API family, not Classic's. Do not assume an API exists; the functions named in this plan were seen in use by working Forever addons on this PC. Anything else: check `https://warcraft.wiki.gg/wiki/Patch_1.60.1/API_changes` or grep the installed addons under `_forever_\Interface\AddOns`.
- Lua 5.1 syntax only (no `goto`, no `//`, no integer/bitwise operators, `unpack` not `table.unpack`).
- Nothing appears on screen until the player opens the window. No sounds. Chat output only as a direct reply to a `/fc` command.
- No network access in game. All data ships in `ForeverCompendium_Data`.
- No code or data copied from Mastercraft (all rights reserved). No Wowhead scraping.
- Licence GPL-3.0. `ForeverCompendium_Data` ships ForeverDB's `LICENSE-DATA.txt` and the licence files it names.
- English only.
- Saved variable: `ForeverCompendiumDB` (account-wide). Data global: `FCData`. Slash command: `/fc`. Addon folders: `ForeverCompendium`, `ForeverCompendium_Data`.
- Every data file is stamped with the game build it came from, and every page footer shows it.
- A fact the pack does not have is shown as "not recorded yet", never guessed.
- Only `Core/Game.lua`, `Core/Init.lua`, `Core/Waypoint.lua`, and files under `UI/` may call game functions. Every other `Core/` file is game-free and has tests.
- Only an open-licensed (OFL) font may be bundled, with its licence file.
- Run tests with `.venv\Scripts\python.exe -m pytest -q`. Commit after each task; end commit messages with `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`.
- Claude cannot launch the game. Steps marked **Owner check (in game)** do not block: append the check to `docs/checklists/project-1-acceptance.md`, deploy, and carry on with the next task. The owner runs the whole list when the coding is done (owner's instruction, 2026-11-26: "focus on the coding aspect for now and making it function").
- The look is decided later (same instruction). Until then the UI uses the default theme from Task 2. No task may depend on a mockup.
- The skill needed to learn a recipe, and how it is learned, comes from the What's Training addon's Forever recipe data (MIT licence, credited), copied into `vendor/whats-training/`. There is no in-game recording step.

## Review Focus

1. **Data addon missing, disabled, or built for another game build.** The window still opens and says so in plain words; no Lua error. (Test in Task 5, UI in Task 10.)
2. **Item not yet in the game's cache** (name or icon comes back nil on first look). Pages show the pack's own name and fill the icon when it arrives. (Test in Task 5; UI in Task 11.)
3. **Optional addons absent or misbehaving** (Auctionator, TomTom missing, or their functions erroring). Pages work without prices or arrows. (Tests in Task 7; Task 13.)
4. **Character with no professions, or level 1 with nothing known.** Profession section shows a plain "no professions yet" page; suggestions and strip do not error. (Tests in Tasks 8, 9.)
5. **No position available** (inside an instance, or map position nil). "Nearest" falls back to the first listed place; nothing errors. (Test in Task 6.)

## File Structure

```
.gitignore  LICENSE  README.md  pyproject.toml
design/tokens.json           the look as values (default now; the chosen look in Task 14)
design/mockups/*.html        browser mockups (Task 14, later)
vendor/whats-training/       Camelot/*.lua recipe files + LICENSE, copied from the What's Training addon
content/learn_ranks.json     hand corrections to the skill needed to learn a recipe
content/gathering.json       node name -> skill needed (from Classic, labelled so)
content/path_overrides.json  hand fixes to the levelling path
content/sources.json         source record, written by the build
tools/fc_tools/
  wago.py        download + read game tables
  whatstraining.py  read the vendored What's Training recipe files
  foreverdb.py   download + load ForeverDB
  recipes.py     tables -> recipe records
  sources.py     ForeverDB -> where-to-get-it records, places
  luaout.py      Python values -> Lua source
  build.py       CLI: writes ForeverCompendium_Data and the test fixture
  deploy.py      CLI: copies both addon folders into the game
ForeverCompendium/
  ForeverCompendium.toc  Bindings.xml  Fonts/
  Core/Init.lua      namespace, events, slash command, saved variables
  Core/Game.lua      every read of game state
  Core/Recipes.lua   recipe lookups, colours, data status
  Core/Search.lua    name search
  Core/Sources.lua   "where to get it", nearest place
  Core/Counts.lua    how many you have
  Core/Prices.lua    Auctionator adapter
  Core/Path.lua      levelling path, shopping list
  Core/State.lua     character snapshot
  Core/Suggest.lua   suggested row + strip contents
  Core/Waypoint.lua  show on map
  UI/Theme.lua  UI/Widgets.lua  UI/List.lua  UI/Window.lua  UI/Link.lua
  UI/MinimapButton.lua  UI/Strip.lua  UI/SuggestRow.lua
  UI/Pages/Home.lua  UI/Pages/Crafting.lua  UI/Pages/Recipe.lua  UI/Pages/Profession.lua
ForeverCompendium_Data/
  ForeverCompendium_Data.toc  Meta.lua  Recipes.lua  Items.lua  Sources.lua  Places.lua  LICENSE-*.txt
tests/
  conftest.py  lua/wowstub.lua  fixtures/data_small.lua  fixtures/csv/*.csv
  test_*.py
```

Every Lua file begins `local ADDON, ns = ...` and attaches one table to `ns` (for example `ns.Recipes`).

## Data pack format (shared by Tasks 3 to 13)

```lua
FCData.meta = { build = "1.60.1.71139", built = "2026-11-26", foreverdb = "<meta.hash>" }
FCData.professions[skillLine] = { name = "Tailoring", kind = "craft" | "gather" }
FCData.recipes[spellID] = {
  name = "Linen Cloak", skillLine = 197,
  yellow = 35, grey = 60,            -- green is floor((yellow + grey) / 2)
  learn = 1 | nil, learnSrc = "fix" | "auto" | "whatstraining" | "item" | "table" | nil,
  how = { "trainer" } | nil,         -- any of trainer, vendor, drop, quest, crafted, world_object, discovery
  trainCost = 100 | nil,             -- copper, when a trainer teaches it
  makes = 2570 | nil, makesCount = 1, enchant = true | nil,
  mats = { 2996, 1, 2320, 1 },       -- itemID, count pairs
  recipeItems = { itemID, ... } | nil,
}
FCData.byProfession[skillLine] = { spellID, ... }   -- sorted by yellow, then name
FCData.byProduct[itemID] = { spellID, ... }
FCData.usedIn[itemID] = { spellID, ... }
FCData.items[itemID] = { name = "Coarse Thread", quality = 1 }
FCData.sources[itemID] = {
  vendors = { { npc = 3364, price = 10 }, ... },    -- price in copper or nil; at most 40
  drops = { { npc = 1, pct = 12.5 }, ... },         -- best 5
  skins = { { npc = 1, pct = 80 }, ... },           -- best 5
  nodes = { { obj = 1731, pct = 100 }, ... },       -- best 5
  zones = { { map = 1429, n = 41 }, ... },          -- for nodes; best 5 by count
  world = 23 | nil,                                 -- world drop, enemy level 23+
}
FCData.npcs[npcID] = { name = "Borya", spots = { { 1454, 0.63, 0.51 }, ... } }  -- uiMap, x, y in 0..1; at most 3
FCData.objs[objID] = { name = "Copper Vein" }
FCData.trainers[skillLine] = { npcID, ... }
FCData.maps[uiMap] = { name = "Westfall", parent = 1415, low = 10, high = 20 }
FCData.gather[skillLine] = { { name = "Copper Vein", skill = 1 }, ... }   -- from content/gathering.json
FCData.pathOverrides[skillLine] = { { from = 1, to = 50, spell = 2963 }, ... }
```

Profession skill lines: crafting `171` Alchemy, `164` Blacksmithing, `333` Enchanting, `202` Engineering, `165` Leatherworking, `197` Tailoring, `185` Cooking, `129` First Aid; gathering `182` Herbalism, `186` Mining, `393` Skinning, `356` Fishing. Gathering lines also carry a few camp recipes; they keep `kind = "gather"`.

---

### Task 1: Repository, test harness, and an addon that loads

**Files:**
- Create: `.gitignore`, `LICENSE` (GPL-3.0 text), `README.md`, `pyproject.toml`
- Create: `tools/fc_tools/__init__.py`, `tools/fc_tools/deploy.py`
- Create: `ForeverCompendium/ForeverCompendium.toc`, `ForeverCompendium/Core/Init.lua`
- Create: `tests/conftest.py`, `tests/lua/wowstub.lua`, `tests/test_harness.py`

**Interfaces:**
- Produces (Python, `tests/conftest.py`): fixture `fc` with `fc.lua` (a `lupa.lua51.LuaRuntime`), `fc.ns` (the addon's shared Lua table), `fc.load(*paths)` (runs each addon file as `chunk("ForeverCompendium", ns)` in order), `fc.data(path="tests/fixtures/data_small.lua")` (runs a data file so `FCData` exists and sets `ns.Data = FCData`), `fc.game(**overrides)` (replaces functions on `ns.Game` with Python-supplied values).
- Produces (Lua, `Core/Init.lua`): `ns.VERSION` (string), `ns.On(event, fn)` (register a handler for a game event), `ns.Print(msg)`, slash command `/fc`.
- Produces (CLI): `python -m fc_tools.deploy` copies `ForeverCompendium` and `ForeverCompendium_Data` (if present) into the folder in env `FC_ADDONS_DIR`, default `C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns`, replacing only those two folders. Exits non-zero with a plain message if the target is not writable.

- [ ] **Step 1: Set up the repository and Python environment**

```powershell
git init -b main
uv venv --python 3.14 .venv
uv pip install --python .venv\Scripts\python.exe lupa pytest
```

`.gitignore`: `.venv/`, `__pycache__/`, `build/`, `.cache/`. `pyproject.toml`: project name `fc-tools`, `[tool.pytest.ini_options] pythonpath = ["tools"]`, `testpaths = ["tests"]`.

- [ ] **Step 2: Write the failing harness test** (`tests/test_harness.py`)

```python
def test_lua_runtime_is_5_1(fc):
    assert fc.lua.eval("_VERSION") == "Lua 5.1"
    assert fc.lua.eval("unpack ~= nil")

def test_init_loads_and_registers_slash(fc):
    fc.load("ForeverCompendium/Core/Init.lua")
    assert fc.ns.VERSION is not None
    assert fc.lua.eval("SLASH_FOREVERCOMPENDIUM1") == "/fc"

def test_events_reach_handlers(fc):
    fc.load("ForeverCompendium/Core/Init.lua")
    seen = []
    fc.ns.On("PLAYER_LEVEL_UP", lambda *a: seen.append(a[0]))
    fc.lua.globals().WowStub.Fire("PLAYER_LEVEL_UP", 23)
    assert seen == [23]
```

- [ ] **Step 3: Run it; expect failure** — `.venv\Scripts\python.exe -m pytest -q` fails with fixture `fc` not found.

- [ ] **Step 4: Write `tests/lua/wowstub.lua` and `tests/conftest.py`**

`wowstub.lua` defines only what `Core/` files touch at load time: `CreateFrame` returning a table with `RegisterEvent`, `UnregisterEvent`, `SetScript`, `GetScript`; `SlashCmdList = {}`; `print` capture into `WowStub.printed`; `WowStub.Fire(event, ...)` calling every frame's `OnEvent` script that registered the event; `C_Timer.After(delay, fn)` that runs `fn` immediately; `GetBuildInfo()` returning `"1.60.1", "71139"`. It does not define UI widgets; `UI/` files are never loaded in tests, except `UI/Theme.lua`, which is a plain table. Create the runtime as `lupa.lua51.LuaRuntime(unpack_returned_tuples=True)` so Lua functions returning several values arrive in Python as tuples and Python stand-ins can return several values to Lua.

- [ ] **Step 5: Write `Core/Init.lua` and the TOC**

TOC lines: `## Interface: 16001`, `## Title: Forever Compendium`, `## Notes: A plain reference for crafting and professions in WoW: Forever. /fc`, `## Version: 0.1.0`, `## SavedVariables: ForeverCompendiumDB`, `## OptionalDeps: Auctionator, TomTom`, `## X-License: GPL-3.0`, then the file list in load order (Init first). `/fc` with no arguments prints `Forever Compendium <version>` for now.

- [ ] **Step 6: Run tests; expect pass.** Write `deploy.py`; run `.venv\Scripts\python.exe -m fc_tools.deploy`; expect `Copied ForeverCompendium -> ...`.

- [ ] **Step 7: Owner check (in game).** Log in, type `/console scriptErrors 1` once, then `/fc`. Expected: chat shows `Forever Compendium 0.1.0`, no error window.

- [ ] **Step 8: Commit** — `git add -A && git commit -m "chore: repository, Lua test harness, loadable addon"`

---

### Task 2: Default theme

The owner picks the real look later (Task 14). This task gives every UI file one place to read colours, sizes, and fonts from, so the later change touches only `design/tokens.json`, `UI/Theme.lua`, and a font file.

**Files:**
- Create: `design/tokens.json`, `ForeverCompendium/UI/Theme.lua`
- Test: `tests/test_theme.py`

**Interfaces:**
- Produces: `ns.Theme` with `color.{bg, panel, panelAlt, border, text, textDim, accent, good, warn, bad, orange, yellow, green, grey}` (each `{r, g, b, a}` in 0..1), `font.{body, heading}` (font file paths), `size.{small, body, heading, title}` (numbers), `space.{xs, s, m, l, xl}` (numbers), `rowHeight`, `window.{width, height}`.

- [ ] **Step 1: Write `design/tokens.json`** with exactly these default values:

```json
{
  "chosen": "default (look not yet picked)",
  "color": {
    "bg":       [0.07, 0.07, 0.08, 0.97],
    "panel":    [0.11, 0.11, 0.13, 1.0],
    "panelAlt": [0.14, 0.14, 0.17, 1.0],
    "border":   [0.24, 0.24, 0.28, 1.0],
    "text":     [0.92, 0.90, 0.85, 1.0],
    "textDim":  [0.62, 0.60, 0.56, 1.0],
    "accent":   [0.90, 0.72, 0.36, 1.0],
    "good":     [0.45, 0.80, 0.45, 1.0],
    "warn":     [0.95, 0.75, 0.30, 1.0],
    "bad":      [0.90, 0.40, 0.35, 1.0],
    "orange":   [1.00, 0.50, 0.25, 1.0],
    "yellow":   [1.00, 1.00, 0.00, 1.0],
    "green":    [0.25, 0.75, 0.25, 1.0],
    "grey":     [0.50, 0.50, 0.50, 1.0]
  },
  "font": { "body": "Fonts\\FRIZQT__.TTF", "heading": "Fonts\\FRIZQT__.TTF" },
  "size": { "small": 11, "body": 13, "heading": 16, "title": 20 },
  "space": { "xs": 4, "s": 8, "m": 12, "l": 16, "xl": 24 },
  "rowHeight": 24,
  "window": { "width": 880, "height": 580 }
}
```

`Fonts\FRIZQT__.TTF` is the game's own built-in font path, so nothing is bundled yet. The four difficulty colours are the game's standard ones.

- [ ] **Step 2: Write the failing test** (`tests/test_theme.py`)

```python
import json

def test_theme_matches_tokens(fc):
    fc.load("ForeverCompendium/UI/Theme.lua")
    tokens = json.load(open("design/tokens.json", encoding="utf-8"))
    for name, rgba in tokens["color"].items():
        got = fc.ns.Theme.color[name]
        assert [round(got[i], 3) for i in (1, 2, 3, 4)] == [round(v, 3) for v in rgba], name
    for group in ("size", "space"):
        for name, value in tokens[group].items():
            assert fc.ns.Theme[group][name] == value
    assert fc.ns.Theme.window.width == tokens["window"]["width"]
```

- [ ] **Step 3: Run; expect failure. Write `UI/Theme.lua`** (a plain table of the token values; no game calls at load time). **Run; expect pass.**

- [ ] **Step 4: Commit** — `git commit -m "feat: default theme tokens"`

---

### Task 3: Build tools: game tables to recipe records

**Files:**
- Create: `tools/fc_tools/wago.py`, `tools/fc_tools/recipes.py`, `tools/fc_tools/whatstraining.py`
- Create: `vendor/whats-training/Camelot/*.lua` and `vendor/whats-training/LICENSE` (copied unchanged from `C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns\WhatsTraining\Crafting\Recipes\Camelot\` and that addon's `LICENSE`; it is MIT, version 11.4.9), `vendor/whats-training/README.md` (one paragraph: what it is, version, where it came from)
- Create: `tests/fixtures/csv/{SkillLineAbility,SkillLine,SpellReagents,SpellName,SpellEffect,ItemSparse,ItemEffect,ItemXItemEffect}.csv`
- Test: `tests/test_wago.py`, `tests/test_recipes_build.py`, `tests/test_whatstraining.py`

**Interfaces:**
- Produces: `wago.TABLES: list[str]` (the eight names above); `wago.latest_build(product="wowf") -> str` (reads `https://wago.tools/api/builds`, a JSON object keyed by product whose first list entry has `"version"`); `wago.fetch_table(name, build, cache_dir) -> Path` (GET `https://wago.tools/db2/<name>/csv?build=<build>`, cached at `<cache_dir>/<build>/<name>.csv`, not re-downloaded if present); `wago.read_table(path) -> list[dict[str, str]]`.
- Produces: `whatstraining.load(dir="vendor/whats-training/Camelot") -> dict[int, dict]`: spell ID -> `{"skill": int, "how": list[str], "cost": int | None}`. Each file is `local _, ns = ...` followed by `ns.Recipes[<skillLine>] = { { spell = , skill = , creates = , teach = , source = { "trainer" }, cost = , ... }, ... }` and may read `ns.L.<ANY_KEY>`. Run each file in `lupa.lua51` with an `ns` whose `L` returns the key name for any key; read `spell`, `skill`, `source` (missing -> empty list), `cost`.
- Produces: `recipes.PROFESSIONS: dict[int, tuple[str, str]]` (skill line -> name, kind, per "Data pack format"); `recipes.Recipe` dataclass with fields `spell, name, skill_line, yellow, grey, learn, learn_src, how, train_cost, makes, makes_count, enchant, mats, recipe_items`; `recipes.build_recipes(tables: dict[str, list[dict]], wt: dict[int, dict], fixes: dict[int, int], known_items: set[int]) -> tuple[dict[int, Recipe], list[str]]` (records, and report lines for dropped rows). `wt` is `whatstraining.load()`'s result; `fixes` is `content/learn_ranks.json`.

Rules `build_recipes` applies (exact column names from the real tables):
- A row of `SkillLineAbility` is a recipe when `SkillLine` is in `PROFESSIONS`, `TrivialSkillLineRankHigh > 0`, and `SpellReagents` has a row for `Spell` with at least one non-zero `Reagent_0..7`.
- `yellow = TrivialSkillLineRankLow`, `grey = TrivialSkillLineRankHigh`. Name from `SpellName.Name_lang`.
- `mats` from `Reagent_i` / `ReagentCount_i` where `Reagent_i != 0`.
- Product: the `SpellEffect` row for the spell with `Effect == 24` gives `makes = EffectItemType`, `makes_count = max(1, round(EffectBasePointsF))`. A row with `Effect == 53` and no `24` row sets `enchant = True`, `makes = None`.
- Teaching items: `ItemXItemEffect.ItemEffectID -> ItemEffect.ID`; the effect's `SpellID` is either the recipe spell or a spell with a `SpellEffect` row `Effect == 36` whose `EffectTriggerSpell` is the recipe spell. Keep only items present in `ItemSparse`.
- `learn`, first that applies: `fixes[spell]` -> `"fix"`; `AcquireMethod == 1` -> `1`, `"auto"`; `wt[spell]["skill"]` -> `"whatstraining"`; lowest `ItemSparse.RequiredSkillRank > 0` among teaching items -> `"item"`; `MinSkillLineRank > 1` -> `"table"`; else `None`.
- `how = wt[spell]["how"]` and `train_cost = wt[spell]["cost"]` when present; `how = ["auto"]` when `AcquireMethod == 1`; else `None`.
- Report line for every recipe where What's Training's skill is higher than `grey` (the recipe would be grey when learned: one of the two sources is wrong).
- A recipe whose product or any material is in neither `ItemSparse` nor `known_items` is dropped and reported as `unreleased: <spell> <name>`.

- [ ] **Step 1: Write the CSV fixtures.** Real header rows (copy them from a downloaded table) and these real data rows only: spells `2331` Minor Mana Potion, `2329` Elixir of Minor Strength, `2963` Bolt of Linen Cloth, `2387` Linen Cloak, `3275` Linen Bandage, `7418` Enchant Bracer - Inferior Stamina, `44950` (taught by item `34261`, Pattern: Green Winter Clothes), plus every row those spells reference. Get them by running `wago.fetch_table` once in a scratch script and filtering; do not type values from memory.

- [ ] **Step 2: Write the failing tests**

```python
WT = {2331: {"skill": 25, "how": ["trainer"], "cost": 100}}

def test_recipe_thresholds_and_mats(tables):
    recs, report = build_recipes(tables, {}, {}, set())
    r = recs[2331]
    assert (r.name, r.skill_line, r.yellow, r.grey) == ("Minor Mana Potion", 171, 65, 105)
    assert r.makes == 2455 and r.makes_count == 1 and not r.enchant
    assert sorted(r.mats) == [(785, 1), (2447, 1), (3371, 1)]

def test_linen_recipes(tables):
    recs, _ = build_recipes(tables, {}, {}, set())
    assert (recs[2963].yellow, recs[2963].grey, recs[2963].mats) == (25, 50, [(2589, 2)])
    assert (recs[2387].yellow, recs[2387].grey, recs[2387].mats) == (35, 60, [(2996, 1), (2320, 1)])
    assert recs[2963].makes == 2996

def test_enchant_has_no_item(tables):
    recs, _ = build_recipes(tables, {}, {}, set())
    assert recs[7418].enchant and recs[7418].makes is None

def test_learn_order(tables):
    recs, _ = build_recipes(tables, WT, {2329: 15}, set())
    assert (recs[2963].learn, recs[2963].learn_src, recs[2963].how) == (1, "auto", ["auto"])   # AcquireMethod 1
    assert (recs[2331].learn, recs[2331].learn_src, recs[2331].how, recs[2331].train_cost) == \
        (25, "whatstraining", ["trainer"], 100)
    assert (recs[2329].learn, recs[2329].learn_src) == (15, "fix")
    assert (recs[44950].learn, recs[44950].learn_src) == (250, "item")       # from Pattern: Green Winter Clothes
    assert 34261 in recs[44950].recipe_items

def test_learn_unknown_when_no_source_has_it(tables):
    recs, _ = build_recipes(tables, {}, {}, set())
    assert recs[2331].learn is None and recs[2331].learn_src is None and recs[2331].how is None

def test_unreleased_recipe_is_dropped_and_reported(tables):
    tables["ItemSparse"] = [r for r in tables["ItemSparse"] if r["ID"] != "2455"]
    recs, report = build_recipes(tables, {}, {}, set())
    assert 2331 not in recs and any("2331" in line for line in report)

def test_whatstraining_reads_the_vendored_files():
    wt = whatstraining.load()
    assert wt[2331] == {"skill": 25, "how": ["trainer"], "cost": 100}
    assert wt[2387]["skill"] == 1 and wt[2387]["how"] == []
    assert len(wt) > 2000

def test_fetch_table_uses_cache(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(wago, "_get", lambda url: calls.append(url) or b"ID\n1\n")
    p1 = wago.fetch_table("SkillLine", "1.60.1.71139", tmp_path)
    p2 = wago.fetch_table("SkillLine", "1.60.1.71139", tmp_path)
    assert p1 == p2 and calls == ["https://wago.tools/db2/SkillLine/csv?build=1.60.1.71139"]
```

(`tables` is a fixture that reads `tests/fixtures/csv/*.csv` with `wago.read_table`.)

- [ ] **Step 3: Run; expect failure. Copy the What's Training files into `vendor/`. Implement `wago.py`, `whatstraining.py`, and `recipes.py`. Run; expect pass.** `wago._get(url) -> bytes` uses `urllib.request` with the default client name; if the site refuses, stop and report, do not disguise the client.

- [ ] **Step 4: Commit** — `git commit -m "feat: build recipe records from game tables"`

---

### Task 4: Build tools: where-to-get-it records, the data addon, and the test fixture

**Files:**
- Create: `tools/fc_tools/foreverdb.py`, `tools/fc_tools/sources.py`, `tools/fc_tools/luaout.py`, `tools/fc_tools/build.py`
- Create: `content/learn_ranks.json` (`{}`), `content/path_overrides.json` (`{}`), `content/gathering.json`
- Create (generated): `ForeverCompendium_Data/*`, `tests/fixtures/data_small.lua`, `content/sources.json`
- Test: `tests/test_sources_build.py`, `tests/test_luaout.py`, `tests/test_pack.py`

**Interfaces:**
- Consumes: `recipes.build_recipes`, `whatstraining.load`, `wago.*` from Task 3.
- Produces: `foreverdb.fetch(cache_dir) -> Path` (downloads `ForeverDB.lua`, `ForeverDB_2.lua`, `ForeverDB_3.lua`, `ForeverDB_4.lua` and every `LICENSE-*.txt` from `https://raw.githubusercontent.com/foreverfraddons/forever-db/main/ForeverDB/`); `foreverdb.load(dir) -> dict` (runs the four files in `lupa.lua51` and converts the tables listed below to Python dicts/lists).
- Produces: `sources.world_to_map(zones: dict, cont: int, wx: float, wy: float) -> tuple[int, float, float] | None`; `sources.build_sources(db: dict, item_ids: set[int]) -> dict` returning keys `sources`, `npcs`, `objs`, `trainers`, `maps` in the pack format.
- Produces: `luaout.dumps(value) -> str` (deterministic: keys sorted, integer-valued numbers written without a decimal point, strings escaped with `%q`-safe rules, `None` values omitted).
- Produces (CLI): `python -m fc_tools.build [--build <version>] [--offline]` writes the data addon, `content/sources.json`, and `build/report.md`; `python -m fc_tools.build --fixture tests/fixtures/data_small.lua --spells 2331,2329,2963,2387,3275,7418` writes a small pack holding only those recipes and everything they reference.

ForeverDB table shapes (seen in the published files, build 2026-11-26):
- `item[id] = {name, quality, reqLevel, itemLevel, class, subclass, invType, icon, ...}` (positional).
- `npc[id] = {name, subtitle|nil, minLv, maxLv, rank}`; `obj[id] = {name}`.
- `vend[itemID] = {npcID, ...}`; `vp[npcID][itemID] = {price, stack}`; `vendx[npcID][itemID] = {p = price, s = stack, ...}`. Price per unit is `price / stack`, rounded up; prefer `vendx`, then `vp`.
- `drop[itemID]`, `skin[itemID]` = flat `{npcID, chancePer10000, ...}`; `odrop[itemID]` = flat `{objID, chancePer10000, ...}`; chance `0` means unknown and sorts last. `world[itemID] = minLevel`.
- `spm["c<npcID>" | "o<objID>"] = {[uiMap] = {x, y, x, y, ...}}` with x, y in 0..1000.
- `spw["c<npcID>" | "o<objID>"] = {{continentMap, worldX, worldY, worldX, worldY, ...}, ...}`.
- `spf.Zones[uiMap] = {map = continentMap, minX, maxX, minY, maxY, low, high}`; `spf.ProfessionTrainers[npcID] = skillLine`; `umap[uiMap] = {name, parentUiMap, ...}`.

Rules:
- `world_to_map`: among zones whose `map` equals `cont` and whose rectangle contains the point, take the one with the smallest area; `x = (maxY - wy) / (maxY - minY)`, `y = (maxX - wx) / (maxX - minX)`. No containing zone -> `None`.
- A spot for an NPC or object: `spm` entries first (divide by 1000), then converted `spw` points. Keep at most 3 per NPC, preferring distinct maps.
- `zones` for an item's nodes: count converted spawn points of its node objects per uiMap; keep the best 5.
- Include an NPC in `npcs` only if a kept source or a trainer list refers to it.
- `build/report.md` lists: recipe count per profession, dropped recipes, recipes with `learn = None` per profession, vendors with no spot, and the share of NPCs having both `spm` and `spw` whose converted `spw` point lands in the same uiMap within 0.03 of the `spm` point (the conversion's self-check).
- `content/gathering.json`: `{"182": [{"name": "Peacebloom", "skill": 1}, ...], "186": [{"name": "Copper Vein", "skill": 1}, ...], "label": "from Classic, not rechecked"}`. Fill it with the Classic node skill requirements, and keep only names that exist in ForeverDB's `obj` table (the build drops and reports the rest).
- `content/sources.json`: one entry per outside source (wago.tools game tables, ForeverDB, What's Training): name, address, licence, what it feeds, build or hash or version, date fetched.
- The build copies `vendor/whats-training/LICENSE` into the data addon as `LICENSE-WhatsTraining.txt`.

- [ ] **Step 1: Write the failing tests**

```python
ZONES = {1431: dict(map=0, minX=-11400.0, maxX=-9600.0, minY=-1900.0, maxY=800.0, low=18, high=30),
         1429: dict(map=0, minX=-10000.0, maxX=-7700.0, minY=-2000.0, maxY=1500.0, low=1, high=10)}

def test_world_to_map_picks_smallest_containing_zone():
    m, x, y = world_to_map(ZONES, 0, -9800.0, 0.0)          # inside both rectangles
    assert m == 1431
    assert abs(x - (800.0 - 0.0) / 2700.0) < 1e-6 and abs(y - (-9600.0 + 9800.0) / 1800.0) < 1e-6

def test_world_to_map_outside_everything():
    assert world_to_map(ZONES, 1, 0.0, 0.0) is None

def test_vendor_price_per_unit_and_spot(db):
    out = build_sources(db, {3371})
    v = out["sources"][3371]["vendors"][0]
    assert v["price"] == 4                                   # vendx p=18, s=5 -> ceil(18 / 5)
    assert out["npcs"][v["npc"]]["spots"][0] == [1454, 0.5, 0.25]

def test_drops_sorted_best_first_unknown_last_capped_at_five(db):
    pcts = [d["pct"] for d in build_sources(db, {2589})["sources"][2589]["drops"]]
    assert len(pcts) == 5 and pcts == sorted(pcts, reverse=True) and 0 not in pcts[:4]

def test_dumps_is_deterministic_lua():
    assert dumps({"b": 1, "a": [1, 2.0, "x\"y"], 3: None}) == '{a={1,2,"x\\"y"},b=1}'

def test_fixture_pack_loads_in_lua(fc):
    fc.data()
    d = fc.lua.globals().FCData
    assert d.meta.build == "1.60.1.71139"
    assert d.recipes[2387].yellow == 35 and d.recipes[2387].grey == 60
    assert d.items[d.recipes[2331].makes].name == "Minor Mana Potion"
    assert d.byProfession[197][1] == 2963                    # Bolt of Linen Cloth sorts first
```

(`db` is a small hand-built dict in the shapes above: item `3371` sold by npc `100` with `vendx[100][3371] = {p=18, s=5}` and `spm["c100"] = {1454: [500, 250]}`; item `2589` with seven drop pairs including one chance `0`.)

- [ ] **Step 2: Run; expect failure. Implement the four modules. Run; expect pass.**

- [ ] **Step 3: Build for real** — `.venv\Scripts\python.exe -m fc_tools.build`. Expected: `ForeverCompendium_Data/` written with `Meta.lua`, `Recipes.lua`, `Items.lua`, `Sources.lua`, `Places.lua`, the licence files, and a TOC (`## Interface: 16001`, `## LoadOnDemand: 1`, `## Title: Forever Compendium Data`). `build/report.md` shows about 2,500 recipes and a conversion self-check above 90%. If the self-check is below 90%, the axis mapping in `world_to_map` is wrong: fix it before continuing.

- [ ] **Step 4: Generate the fixture** with the `--fixture` command above; rerun tests; expect pass.

- [ ] **Step 5: Commit** — `git commit -m "feat: data addon built from game tables and ForeverDB"`

---

### Task 5: Recipe lookups, colours, search, data status

**Files:**
- Create: `ForeverCompendium/Core/Recipes.lua`, `ForeverCompendium/Core/Search.lua`
- Test: `tests/test_recipes.py`, `tests/test_search.py`

**Interfaces:**
- Consumes: `ns.Data` (the pack), `ns.Game.Build()` (Task 8; stubbed in tests).
- Produces:
  - `Recipes.Get(spellID) -> recipe|nil` (the pack record plus `spell` and `green`)
  - `Recipes.ForProfession(skillLine) -> {recipe, ...}`; `Recipes.Making(itemID) -> {recipe, ...}`; `Recipes.UsedIn(itemID) -> {recipe, ...}` (empty table when none)
  - `Recipes.Colour(recipe, skill) -> "orange"|"yellow"|"green"|"grey"`: below `yellow` orange, below `green` yellow, below `grey` green, else grey
  - `Recipes.Chance(recipe, skill) -> number`: `1` when orange, `0` when grey, otherwise `(grey - skill) / (grey - yellow)`
  - `Recipes.ItemName(itemID) -> string` (pack name, else `"Item <id>"`)
  - `Recipes.Status() -> "ok"|"missing"|"stale", packBuild|nil, gameBuild`: `missing` when `ns.Data` is nil, `stale` when the pack's build differs from `ns.Game.Build()`
  - `Recipes.Footer() -> string`: `"Source: game data + ForeverDB · build <packBuild>"`, with `" · game is now <gameBuild>"` appended when stale
  - `Search.Find(text, limit) -> { {kind = "recipe"|"item"|"profession", id, name}, ... }`: case-insensitive substring over recipe, item, and profession names; names starting with the text first, then alphabetical; `limit` defaults to 30; text shorter than 2 characters returns `{}`

- [ ] **Step 1: Write the failing tests**

```python
def test_colour_bands(fc):                       # Linen Cloak: yellow 35, grey 60, green 47
    R = fc.ns.Recipes; r = R.Get(2387)
    assert r.green == 47
    assert [R.Colour(r, s) for s in (1, 34, 35, 46, 47, 59, 60, 300)] == \
        ["orange", "orange", "yellow", "yellow", "green", "green", "grey", "grey"]

def test_chance(fc):
    R = fc.ns.Recipes; r = R.Get(2387)
    assert R.Chance(r, 10) == 1 and R.Chance(r, 35) == 1 and R.Chance(r, 60) == 0
    assert abs(R.Chance(r, 40) - 0.8) < 1e-9

def test_lists(fc):
    R = fc.ns.Recipes
    assert [r.spell for r in R.ForProfession(197).values()] == [2963, 2387]
    bolt = R.Get(2963).makes
    assert [r.spell for r in R.UsedIn(bolt).values()] == [2387]
    assert [r.spell for r in R.Making(bolt).values()] == [2963]
    assert len(R.UsedIn(999999)) == 0 and R.Get(999999) is None

def test_item_name_fallback(fc):
    assert fc.ns.Recipes.ItemName(999999) == "Item 999999"

def test_status_missing(fc_nodata):
    assert fc_nodata.ns.Recipes.Status()[0] == "missing"
def test_status_stale(fc):
    fc.game(Build=lambda: "1.60.2.80000")
    status, pack, game = fc.ns.Recipes.Status()
    assert (status, pack, game) == ("stale", "1.60.1.71139", "1.60.2.80000")
    assert fc.ns.Recipes.Footer().endswith("game is now 1.60.2.80000")

def test_search(fc):
    S = fc.ns.Search
    names = [x.name for x in S.Find("linen").values()]
    assert names[0].lower().startswith("linen") and "Bolt of Linen Cloth" in names
    assert len(S.Find("l")) == 0
    assert S.Find("TAILOR")[1].kind == "profession"
```

(`fc` here has loaded Init, Recipes, Search and called `fc.data()` and `fc.game(Build=lambda: "1.60.1.71139")`; `fc_nodata` skips `fc.data()`.)

- [ ] **Step 2: Run; expect failure. Implement both files. Run; expect pass.**
- [ ] **Step 3: Commit** — `git commit -m "feat: recipe lookups, difficulty colours, search"`

---

### Task 6: Where to get it

**Files:**
- Create: `ForeverCompendium/Core/Sources.lua`
- Test: `tests/test_sources.py`

**Interfaces:**
- Consumes: `ns.Data`, `Recipes.Making`, `Recipes.ItemName`.
- Produces:
  - `Sources.For(itemID, zone) -> { source, ... }` where `zone = { map = uiMap|nil, x = number|nil, y = number|nil }` and `source = { kind, text, npc|nil, map|nil, x|nil, y|nil, recipe|nil, price|nil }`. Order: every `"vendor"` (one entry: the nearest vendor), then `"craft"` (one per recipe that makes it), then `"gather"`, then `"skin"`, then `"drop"` entries best first, then `"world"`. Empty table when the pack has nothing.
  - `Sources.Nearest(npcIDs, zone) -> npcID|nil, spot|nil`: among NPCs with a spot on `zone.map`, the one closest to `zone.x, zone.y` (if x or y is nil, the first with a spot on that map); else the first with a spot on a map sharing `zone.map`'s parent; else the first with any spot; else the first NPC and `nil`.
- Exact text:
  - vendor: `Sold by <npc name>, <map name>` (no map name when there is no spot)
  - craft: `Made with <profession name>: <recipe name>`
  - gather: `Gathered from <object name> in <map1>, <map2>, <map3>` (up to three maps; `Gathered from <object name>` when no zones)
  - skin: `Skinned from <npc name> (<pct>%)`; drop: `Dropped by <npc name> (<pct>%)`; unknown chance omits the bracket
  - world: `World drop from enemies level <n> and up`
  - Percentages print with no decimals at 10 and above, one decimal below.

- [ ] **Step 1: Write the failing tests** using a hand-written pack `tests/fixtures/data_sources.lua` (item `10` sold by npcs `1` at `{1429, 0.2, 0.2}`, `2` at `{1429, 0.8, 0.8}`, `3` at `{1431, 0.5, 0.5}`; maps `1429` and `1431` share parent `13`; item `11` made by recipe `500`; item `12` with nodes, zones, drops at 45, 8.25, and unknown chance, and `world = 23`).

```python
def test_order_and_texts(fc):
    out = [ (s.kind, s.text) for s in fc.ns.Sources.For(12, fc.lua.table(map=1429)).values() ]
    assert out == [
        ("gather", "Gathered from Copper Vein in Elwynn Forest, Duskwood"),
        ("drop", "Dropped by Kobold Miner (45%)"),
        ("drop", "Dropped by Kobold Digger (8.3%)"),
        ("drop", "Dropped by Rockjaw"),
        ("world", "World drop from enemies level 23 and up"),
    ]

def test_nearest_vendor_same_map(fc):
    s = fc.ns.Sources.For(10, fc.lua.table(map=1429, x=0.75, y=0.75))[1]
    assert (s.kind, s.npc, s.map) == ("vendor", 2, 1429)
    assert s.text == "Sold by Vendor Two, Elwynn Forest"

def test_nearest_without_position_takes_first_on_map(fc):
    assert fc.ns.Sources.For(10, fc.lua.table(map=1429))[1].npc == 1

def test_nearest_falls_back_to_sibling_map_then_any(fc):
    assert fc.ns.Sources.For(10, fc.lua.table(map=1431))[1].npc == 3
    assert fc.ns.Sources.For(10, fc.lua.table())[1].npc == 1     # no position at all (in a dungeon)

def test_craft_source_and_unknown_item(fc):
    s = fc.ns.Sources.For(11, fc.lua.table(map=1429))[1]
    assert (s.kind, s.recipe, s.text) == ("craft", 500, "Made with Tailoring: Test Bolt")
    assert len(fc.ns.Sources.For(999999, fc.lua.table())) == 0
```

- [ ] **Step 2: Run; expect failure. Implement. Run; expect pass.**
- [ ] **Step 3: Commit** — `git commit -m "feat: where-to-get-it sources with nearest place"`

---

### Task 7: Counts and prices

**Files:**
- Create: `ForeverCompendium/Core/Counts.lua`, `ForeverCompendium/Core/Prices.lua`
- Test: `tests/test_counts_prices.py`

**Interfaces:**
- Consumes: `ns.Game.BagCount(itemID)`, `ns.Game.TotalCount(itemID)` (bags plus bank; Task 8), `ns.Data.sources`.
- Produces:
  - `Counts.Have(itemID) -> { bags = n, bank = n }` (`bank = max(0, total - bags)`)
  - `Counts.Missing(recipe, crafts) -> { {item, need, have, short}, ... }` (one row per material; `have` is bags only; `short = max(0, need - have)`; `crafts` defaults to 1)
  - `Prices.Available() -> boolean` (the global `Auctionator` and `Auctionator.API.v1.GetAuctionPriceByItemID` exist)
  - `Prices.Cost(itemID) -> copper|nil, "vendor"|"auction"|nil`: the lowest vendor price in the pack if any; otherwise `Auctionator.API.v1.GetAuctionPriceByItemID("ForeverCompendium", itemID)` inside `pcall`; an error or nil gives `nil, nil`
  - `Prices.RecipeCost(recipe) -> copper|nil, complete` (sum over materials; `complete` is false if any material had no price; `nil` when none had)
  - `Prices.Format(copper) -> string` such as `1g 20s 5c`, `45s`, `8c`

- [ ] **Step 1: Write the failing tests**

```python
def test_have_and_missing(fc):
    fc.game(BagCount=lambda i: {2996: 0, 2320: 3}.get(i, 0), TotalCount=lambda i: {2996: 4, 2320: 3}.get(i, 0))
    assert dict(fc.ns.Counts.Have(2996)) == {"bags": 0, "bank": 4}
    rows = list(fc.ns.Counts.Missing(fc.ns.Recipes.Get(2387), 2).values())
    assert [(r.need, r.have, r.short) for r in rows] == [(2, 0, 2), (2, 3, 0)]

def test_prices_without_auctionator(fc):
    assert fc.ns.Prices.Available() is False
    cost, src = fc.ns.Prices.Cost(2320)                       # vendor item in the fixture
    assert src == "vendor" and cost > 0
    assert fc.ns.Prices.Cost(2589) == (None, None)            # no vendor, no Auctionator

def test_prices_with_auctionator_and_when_it_errors(fc):
    fc.lua.execute('Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function(id, item) '
                   'if item == 2589 then return 150 end error("boom") end } } }')
    assert fc.ns.Prices.Cost(2589) == (150, "auction")
    assert fc.ns.Prices.Cost(2996) == (None, None)            # no vendor sells it and Auctionator raised: no error escapes

def test_format(fc):
    f = fc.ns.Prices.Format
    assert [f(12005), f(4500), f(8), f(10000)] == ["1g 20s 5c", "45s", "8c", "1g"]
```

- [ ] **Step 2: Run; expect failure. Implement. Run; expect pass.**
- [ ] **Step 3: Commit** — `git commit -m "feat: material counts and optional Auctionator prices"`

---

### Task 8: Game reads and character state

**Files:**
- Create: `ForeverCompendium/Core/Game.lua`, `ForeverCompendium/Core/State.lua`
- Modify: `ForeverCompendium/Core/Init.lua` (wire events to `State.Refresh`)
- Test: `tests/test_state.py`

**Interfaces:**
- Produces (`ns.Game`, each a small wrapper; this is where the game functions are named):
  - `Game.Build() -> "1.60.1.71139"` from `GetBuildInfo()` (version and build number joined with a dot)
  - `Game.Level() -> number` (`UnitLevel("player")`)
  - `Game.Professions() -> { {skillLine, name, skill, max}, ... }`: for each non-nil index returned by `GetProfessions()`, `GetProfessionInfo(index)` gives `name, icon, skill, maxSkill, _, _, skillLine`; keep those whose `skillLine` is in `ns.Data.professions`. If `GetProfessions` is missing or returns nothing, fall back to `GetNumSkillLines()` / `GetSkillLineInfo(i)` (`name, isHeader, _, rank, _, _, maxRank`) matched by name.
  - `Game.KnowsSpell(spellID) -> boolean` (`IsPlayerSpell`)
  - `Game.BagCount(itemID)` = `C_Item.GetItemCount(itemID, false)`; `Game.TotalCount(itemID)` = `C_Item.GetItemCount(itemID, true)`
  - `Game.Zone() -> { map, name, subzone, x, y, inInstance, instanceName }` from `C_Map.GetBestMapForUnit("player")`, `GetRealZoneText()`, `GetSubZoneText()`, `C_Map.GetPlayerMapPosition(map, "player")` (may be nil), `IsInInstance()`, `GetInstanceInfo()`
  - `Game.OpenProfession() -> skillLine|nil` (`C_TradeSkillUI.GetBaseProfessionInfo().professionID` while the profession window is open, tracked by `TRADE_SKILL_SHOW` / `TRADE_SKILL_CLOSE`)
  - `Game.TrackedQuestTitle() -> string|nil` (`C_SuperTrack.GetSuperTrackedQuestID()` then `C_QuestLog.GetTitleForQuestID`; nil on any failure)
  - Every wrapper guards a missing function and returns its empty value instead of erroring.
- Produces (`ns.State`):
  - `State.Get() -> { level, zone, professions, openProfession, quest, pinned }` (`pinned` = `ForeverCompendiumDB.pinnedRecipe`)
  - `State.Refresh()` re-reads through `ns.Game` and calls listeners only if something changed
  - `State.OnChange(fn)`
  - `State.Profession(skillLine) -> {skillLine, name, skill, max}|nil`
  - `State.Known(skillLine) -> { [spellID] = true }` for that profession's recipes, via `Game.KnowsSpell`
- Init wiring: `PLAYER_ENTERING_WORLD`, `PLAYER_LEVEL_UP`, `ZONE_CHANGED`, `ZONE_CHANGED_INDOORS`, `ZONE_CHANGED_NEW_AREA`, `SKILL_LINES_CHANGED`, `NEW_RECIPE_LEARNED`, `TRADE_SKILL_SHOW`, `TRADE_SKILL_CLOSE`, `BAG_UPDATE_DELAYED`, `SUPER_TRACKING_CHANGED` each schedule one `State.Refresh()` through `C_Timer.After(0.2, ...)`, coalesced so a burst of events refreshes once.

- [ ] **Step 1: Write the failing tests**

```python
def test_snapshot_and_change_notification(fc):
    fc.game(Level=lambda: 22, Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=30, max=75)),
            Zone=lambda: fc.lua.table(map=1436, name="Westfall", subzone="Moonbrook", inInstance=False),
            OpenProfession=lambda: None, TrackedQuestTitle=lambda: None, KnowsSpell=lambda s: s == 2963)
    calls = []
    fc.ns.State.OnChange(lambda: calls.append(1))
    fc.ns.State.Refresh(); fc.ns.State.Refresh()
    assert len(calls) == 1                                   # second refresh saw no change
    s = fc.ns.State.Get()
    assert (s.level, s.zone.name, s.professions[1].skill) == (22, "Westfall", 30)
    assert dict(fc.ns.State.Known(197)) == {2963: True}
    fc.game(Level=lambda: 23); fc.ns.State.Refresh()
    assert len(calls) == 2

def test_no_professions(fc):
    fc.game(Level=lambda: 1, Professions=lambda: fc.lua.table(), Zone=lambda: fc.lua.table(name="Northshire"),
            OpenProfession=lambda: None, TrackedQuestTitle=lambda: None, KnowsSpell=lambda s: False)
    fc.ns.State.Refresh()
    assert len(fc.ns.State.Get().professions) == 0 and fc.ns.State.Profession(197) is None

def test_event_burst_refreshes_once(fc):
    n = []
    fc.ns.State.OnChange(lambda: n.append(1))
    fc.lua.execute('WowStub.HoldTimers()')
    for e in ("BAG_UPDATE_DELAYED", "BAG_UPDATE_DELAYED", "ZONE_CHANGED"):
        fc.lua.globals().WowStub.Fire(e)
    fc.game(Level=lambda: 40)
    fc.lua.execute('WowStub.RunTimers()')
    assert len(n) == 1
```

(Add `WowStub.HoldTimers()` / `WowStub.RunTimers()` to the stub: while held, `C_Timer.After` queues instead of running.)

- [ ] **Step 2: Run; expect failure. Implement `State.lua`, `Game.lua`, and the Init wiring. Run; expect pass.** `Game.lua` is loaded in tests only to confirm it loads without game functions present and every wrapper returns its empty value: add `test_game_wrappers_survive_missing_api` asserting `Game.Level() == 0`, `len(Game.Professions()) == 0`, `Game.BagCount(1) == 0`, `Game.OpenProfession() is None`.
- [ ] **Step 3: Commit** — `git commit -m "feat: character state from guarded game reads"`

---

### Task 9: Levelling path, suggestions, and strip contents

**Files:**
- Create: `ForeverCompendium/Core/Path.lua`, `ForeverCompendium/Core/Suggest.lua`
- Test: `tests/test_path.py`, `tests/test_suggest.py`

**Interfaces:**
- Consumes: `Recipes.*`, `Prices.Cost`, `Counts.Missing`, `Sources.For`, `State.Get`, `State.Known`.
- Produces:
  - `Path.Build(skillLine, from, to, known, costOf) -> { step, ... }` where `known = { [spellID] = true }`, `costOf(itemID) -> number|nil`, and a step is `{ kind = "craft", from, to, spell, crafts }`, `{ kind = "trainer", at }`, or `{ kind = "rank", at, name }`
  - `Path.Next(skillLine, skill, max, known, costOf) -> first three steps` of `Path.Build(skillLine, skill, 300, ...)`, with a rank step inserted when `skill == max`
  - `Path.Shopping(steps) -> { {item, need}, ... }` summed over craft steps, largest need first
  - `Suggest.For(state) -> { {page, id, title}, ... }` (at most 3)
  - `Suggest.Strip(state) -> { {key, text, page|nil, id|nil}, ... }`
- `Path.Build` algorithm. Walk `s` from `from` up to `to - 1`:
  1. Rank caps `75` Journeyman, `150` Expert, `225` Artisan: when `s` equals a cap, emit one `{kind = "rank", at = s, name = <name>}` and continue. (Classic values; the page labels them "from Classic, not rechecked".)
  2. An override in `ns.Data.pathOverrides[skillLine]` with `from <= s < to` picks its spell.
  3. Otherwise the candidates are recipes of the profession that are learnable (`known[spell]`, or `learn ~= nil and learn <= s`) and orange or yellow at `s`. Pick the lowest `craftCost / Recipes.Chance(recipe, s)`, where `craftCost` is the sum over materials of `count * cost`; a material for which `costOf` returns nil is charged the dearest unit cost among all materials of all candidates at that skill point, or 1 if none has a cost. Ties: fewer distinct materials, then lower spell ID.
  4. No candidate: emit `{kind = "trainer", at = s}` and stop.
  5. Add `1 / Chance` expected crafts to the current craft step; start a new step when the spell changes. On closing a step, `crafts = ceil(sum - 1e-9)`.
- `Suggest.For` rules, in order, skipping duplicates: (1) `state.openProfession` -> `{page = "profession", id, title = "<Name> <skill> · next steps"}`; (2) `state.pinned` with any material short -> `{page = "recipe", id, title = "<Recipe> · <n> materials short"}`; (3) each crafting profession the character has -> its profession page, same title form; (4) each gathering profession -> `{page = "profession", id, title = "<Name> <skill> · where to gather"}`. No professions -> `{ {page = "crafting", title = "Browse all recipes"} }`.
- `Suggest.Strip` entries, in order: `place` (`<instanceName>` when in an instance, else `<zone> · <subzone>`, or just `<zone>` when the subzone is empty); `level` (`Level <n>`); one `prof` per profession (`<Name> <skill>`, `page = "profession"`); `quest` (`On: <title>`) only when there is one; `need` only when a recipe is pinned and something is short: `Need: <short> <item name> · <text of Sources.For(item, zone)[1]>` for the first short material, `page = "recipe"`.

- [ ] **Step 1: Write the failing tests**

```python
ONE = lambda item: 1          # every material costs 1: "fewest materials"

def test_tailoring_path_matches_hand_calculation(fc):
    known = fc.lua.table_from({2963: True, 2387: True})
    steps = list(fc.ns.Path.Build(197, 1, 40, known, ONE).values())
    assert [(s.kind, s["from"], s.to, s.spell, s.crafts) for s in steps] == [
        ("craft", 1, 26, 2963, 25),      # Bolt of Linen Cloth while it is the cheapest per point
        ("craft", 26, 40, 2387, 15),     # Linen Cloak: 10 certain crafts, then 4 points at 96/92/88/84%
    ]

def test_path_stops_at_trainer_when_nothing_is_learnable(fc):
    # The fixture's two Alchemy recipes need skill 15 (2329) and 25 (2331) and are not known.
    steps = list(fc.ns.Path.Build(171, 1, 40, fc.lua.table(), ONE).values())
    assert [(s.kind, s.at) for s in steps] == [("trainer", 1)]

def test_auto_learned_recipes_need_no_known_set(fc):
    # Both Tailoring recipes in the fixture are learned with the profession (learn = 1).
    steps = list(fc.ns.Path.Build(197, 1, 40, fc.lua.table(), ONE).values())
    assert [(s.spell, s.crafts) for s in steps] == [(2963, 25), (2387, 15)]

def test_rank_step_at_cap(fc):
    known = fc.lua.table_from({2387: True})
    steps = list(fc.ns.Path.Next(197, 75, 75, known, ONE).values())
    assert (steps[0].kind, steps[0].at, steps[0].name) == ("rank", 75, "Journeyman")

def test_cost_function_changes_the_pick(fc):
    known = fc.lua.table_from({2963: True, 2387: True})
    bolt = fc.ns.Recipes.Get(2963).makes
    dear_linen = lambda item: 1 if item == bolt else (50 if item == 2589 else 1)
    first = fc.ns.Path.Build(197, 1, 20, known, dear_linen)[1]
    assert first.spell == 2387

def test_shopping_list(fc):
    known = fc.lua.table_from({2963: True})
    steps = fc.ns.Path.Build(197, 1, 11, known, ONE)
    rows = list(fc.ns.Path.Shopping(steps).values())
    assert [(r.item, r.need) for r in rows] == [(2589, 20)]   # 10 bolts x 2 Linen Cloth

def test_suggestions(fc, state):
    s = state(professions=[(197, "Tailoring", 30, 75), (186, "Mining", 12, 75)], open=197)
    out = [(x.page, x.id, x.title) for x in fc.ns.Suggest.For(s).values()]
    assert out == [("profession", 197, "Tailoring 30 · next steps"),
                   ("profession", 186, "Mining 12 · where to gather")]

def test_suggestions_with_no_professions(fc, state):
    out = list(fc.ns.Suggest.For(state(professions=[])).values())
    assert [(x.page, x.title) for x in out] == [("crafting", "Browse all recipes")]

def test_strip(fc, state):
    s = state(level=22, zone=("Westfall", "Moonbrook"), professions=[(197, "Tailoring", 30, 75)], quest="The Defias Brotherhood")
    assert [(e.key, e.text) for e in fc.ns.Suggest.Strip(s).values()] == [
        ("place", "Westfall · Moonbrook"), ("level", "Level 22"),
        ("prof", "Tailoring 30"), ("quest", "On: The Defias Brotherhood")]

def test_strip_in_instance_and_with_pinned_recipe(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0)
    s = state(level=22, instance="The Deadmines", professions=[], pinned=2387)
    e = list(fc.ns.Suggest.Strip(s).values())
    assert e[0].text == "The Deadmines"
    assert e[-1].key == "need" and e[-1].text.startswith("Need: 1 Bolt of Linen Cloth · Made with Tailoring")
```

(`state(...)` is a conftest helper building the Lua table `State.Get()` returns. Linen Cloth is item `2589` in the generated fixture; if the fixture shows a different ID, the fixture is authoritative and the test constant changes.)

- [ ] **Step 2: Run; expect failure. Implement both files. Run; expect pass.**
- [ ] **Step 3: Commit** — `git commit -m "feat: levelling path, suggestions, strip contents"`

---

### Task 10: Window shell

**Files:**
- Create: `ForeverCompendium/UI/Widgets.lua`, `UI/List.lua`, `UI/Window.lua`, `UI/Link.lua`, `UI/MinimapButton.lua`, `UI/Pages/Home.lua`, `ForeverCompendium/Bindings.xml`
- Modify: `ForeverCompendium/ForeverCompendium.toc`, `Core/Init.lua` (`/fc` toggles the window; `/fc <text>` opens search results)
- Test: `tests/test_nav.py` (history and saved-list logic only)

**Interfaces:**
- Consumes: `ns.Theme`, `Recipes.Status`, `Recipes.Footer`, `Search.Find`.
- Produces:
  - `ns.UI.Toggle()`, `ns.UI.Open(page, id)`, `ns.UI.Back()`
  - `ns.UI.RegisterPage(name, { title = function(id) -> string, build = function(parent) -> frame, show = function(frame, id), wowhead = function(id) -> url|nil })`
  - `ns.UI.Refresh()` re-shows the current page (called from `State.OnChange` while the window is open)
  - `ns.UI.ShowLink(url)` (`UI/Link.lua`): a small box with the address selected and the line `Press Ctrl+C, then Escape`
  - `ns.Widgets.Panel(parent)`, `.Heading(parent, text)`, `.Text(parent, text, dim)`, `.Button(parent, text, onClick)`, `.Chip(parent, text, onClick)`, `.Icon(parent, itemID)` (uses `C_Item.GetItemIconByID`; when nil shows a blank square and requests the item with `C_Item.RequestLoadItemDataByID`, filling in on `GET_ITEM_INFO_RECEIVED`)
  - `ns.List.Create(parent, rowHeight, buildRow, fillRow) -> list` with `list:SetItems(array)`: a recycled-row scrolling list (mouse wheel and a thin scroll bar)
  - `ns.Nav` (game-free, in `UI/Window.lua`'s companion section or its own small file `Core/Nav.lua` if cleaner): `Nav.Push(page, id)`, `Nav.Back() -> page, id|nil`, `Nav.Recents() -> list` (most recent first, no duplicates, at most 20), `Nav.ToggleFavourite(page, id) -> boolean`, `Nav.Favourites() -> list`, all stored in `ForeverCompendiumDB`
- Window behaviour: size from `Theme.window`; movable by its title bar; position and scale saved in `ForeverCompendiumDB.window`; closes with Escape (`tinsert(UISpecialFrames, name)`); left navigation `Suggested`, `Crafting`, `Professions`, `Favourites`, `Recent`; search box top right showing `Search.Find` results as a list; star button on the page header; footer shows `Recipes.Footer()` and a `Wowhead` button when the page provides an address.
- Data loading: the first `UI.Toggle()` calls `C_AddOns.LoadAddOn("ForeverCompendium_Data")`, sets `ns.Data = FCData`. If `Recipes.Status()` is `"missing"`, the page area shows `The data addon (ForeverCompendium_Data) is not installed or is turned off. Enable it in the AddOns list and reload.` and nothing else is clickable. If `"stale"`, pages work and the footer shows the mismatch.
- Wowhead addresses: `https://www.wowhead.com/forever/spell=<id>` and `https://www.wowhead.com/forever/item=<id>`. Before relying on this, open one of each in a browser; if the pattern is wrong, correct it here and in Tasks 11 and 12.
- Minimap button: a round button at a saved angle; left click toggles the window; dragging moves it around the minimap. TOC also gets `## AddonCompartmentFunc: ForeverCompendium_OnCompartmentClick`.
- Key binding: `Bindings.xml` with one binding `FOREVERCOMPENDIUM_TOGGLE` under header `Forever Compendium`, labelled `Open or close the Compendium`.

- [ ] **Step 1: Write the failing tests** (`tests/test_nav.py`)

```python
def test_history_and_recents(fc):
    N = fc.ns.Nav
    N.Push("recipe", 2331); N.Push("profession", 197); N.Push("recipe", 2331)
    assert [(r.page, r.id) for r in N.Recents().values()] == [("recipe", 2331), ("profession", 197)]
    assert tuple(N.Back()) == ("profession", 197)
    assert tuple(N.Back()) == ("recipe", 2331)
    assert N.Back() is None

def test_recents_capped_at_twenty(fc):
    for i in range(1, 31): fc.ns.Nav.Push("recipe", i)
    r = list(fc.ns.Nav.Recents().values())
    assert len(r) == 20 and r[0].id == 30

def test_favourites_toggle_and_persist(fc):
    N = fc.ns.Nav
    assert N.ToggleFavourite("recipe", 2331) is True
    assert N.ToggleFavourite("recipe", 2331) is False
    N.ToggleFavourite("profession", 197)
    assert fc.lua.eval("#ForeverCompendiumDB.favourites") == 1
```

- [ ] **Step 2: Run; expect failure. Implement `Nav`, then the UI files. Run; expect pass.**
- [ ] **Step 3: Deploy and Owner check (in game).** `/fc` opens the window; it looks like the chosen mockup's frame; drag it, `/reload`, it is where it was left; Escape closes it; the key binding appears under Options > Keybindings > Forever Compendium and toggles it; the minimap button toggles it; typing `linen` in search lists results; with `ForeverCompendium_Data` disabled in the AddOns list the window shows the "not installed or is turned off" line and no error.
- [ ] **Step 4: Commit** — `git commit -m "feat: window shell, navigation, search, link box, minimap button"`

---

### Task 11: Recipe page and crafting front page

**Files:**
- Create: `ForeverCompendium/UI/Pages/Recipe.lua`, `UI/Pages/Crafting.lua`
- Create: `ForeverCompendium/Core/RecipeView.lua` (game-free view model)
- Test: `tests/test_recipe_view.py`

**Interfaces:**
- Consumes: `Recipes.*`, `Sources.For`, `Counts.*`, `Prices.*`, `State.*`, `ns.UI.RegisterPage`, `ns.Widgets`, `ns.List`.
- Produces:
  - `RecipeView.Build(spellID, state) -> view` with `title`, `sub` (`<Profession> · makes <n>` or `<Profession> · enchantment`), `colours` (`{orange = learn|nil, yellow, green, grey}`), `yourColour` (colour at the character's skill, nil without the profession), `known` (boolean), `mats` (rows `{item, name, need, bags, bank, short, where, whereKind, npc, map, x, y, recipe, price}`), `learn` (line of text), `usedIn` (rows `{spell, name}`), `cost` (formatted total or nil), `costNote`
  - `RecipeView.CanMake(state) -> { {spell, name, times}, ... }`: recipes the character knows with every material in bags, `times` = how many crafts the bags allow, most first
  - Pages `"recipe"` (id = spell ID) and `"crafting"` registered with `ns.UI`
- Exact text:
  - `learn`: `Known` when known. Otherwise built from `how` and `learn`: `Learned with the profession` (`how` has `auto`); `Trainer, skill <n> · costs <Prices.Format(trainCost)>` (`how` has `trainer`; drop the cost part when `trainCost` is nil); `Recipe sold by a vendor, skill <n>` (`vendor`); `Recipe drops from enemies, skill <n>` (`drop`); `Recipe from a quest, skill <n>` (`quest`); several kinds joined with ` or ` in that order, the skill written once at the end; `Taught by <item name>, skill <n>` when `how` is nil and `learnSrc == "item"` (first recipe item); `Skill <n>` when only the number is known; `Skill needed to learn: not recorded yet` when `learn` is nil
  - `costNote`: `Vendor and Auctionator prices` when complete; `Some materials have no price` when partial; nil when `cost` is nil
  - A material with no source shows `No source recorded yet` in `where`.
- Recipe page layout (from the spec sketch): header with icon, title, sub, star, `Pin` button (sets `ForeverCompendiumDB.pinnedRecipe`; shows `Unpin` when pinned); the four colour numbers with the character's current colour marked; `YOU NEED` table with columns need, name, have (`<bags>/<need>`, and ` (+<bank> in bank)` when bank > 0, in `Theme.color.good` when not short), where to get it, and a `Show on map` button when the row has a place (Task 13 gives it its action; until then the button is hidden); `HOW YOU LEARN IT`; `USED IN`; cost line. Clicking a crafted material or a `USED IN` row opens that recipe. Footer Wowhead address: the spell.
- Crafting front page: `What you can make right now` (from `CanMake`; when the character has no professions: `You have no crafting professions yet.`), then `All recipes` as a list filtered by a profession selector and the search text, each row coloured by `Recipes.Colour` at the character's skill.

- [ ] **Step 1: Write the failing tests**

```python
def test_recipe_view_for_a_tailor(fc, state):
    fc.game(BagCount=lambda i: {2320: 3}.get(i, 0), TotalCount=lambda i: {2320: 3, 2996: 4}.get(i, 0),
            KnowsSpell=lambda s: s == 2387)
    v = fc.ns.RecipeView.Build(2387, state(professions=[(197, "Tailoring", 40, 75)], zone_map=1429))
    assert (v.title, v.sub, v.known, v.learn) == ("Linen Cloak", "Tailoring · makes 1", True, "Known")
    assert (v.colours.yellow, v.colours.green, v.colours.grey, v.yourColour) == (35, 47, 60, "yellow")
    bolt, thread = v.mats[1], v.mats[2]
    assert (bolt.need, bolt.bags, bolt.bank, bolt.short) == (1, 0, 4, 1)
    assert bolt.whereKind == "craft" and bolt.recipe == 2963
    assert (thread.short, thread.whereKind) == (0, "vendor") and thread.where.startswith("Sold by ")

def test_recipe_view_learn_line_and_no_profession(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.RecipeView.Build(2331, state(professions=[]))
    assert v.learn == "Trainer, skill 25 · costs 1s"          # from What's Training: skill 25, 100 copper
    assert v.colours.orange == 25 and v.yourColour is None and v.known is False
    assert fc.ns.RecipeView.Build(2963, state(professions=[])).learn == "Learned with the profession"

def test_recipe_view_unknown_learn_rank(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute("FCData.recipes[2331].learn = nil; FCData.recipes[2331].how = nil")
    assert fc.ns.RecipeView.Build(2331, state(professions=[])).learn == "Skill needed to learn: not recorded yet"

def test_enchant_sub_line(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    assert fc.ns.RecipeView.Build(7418, state(professions=[])).sub == "Enchanting · enchantment"

def test_can_make(fc, state):
    linen = 2589
    fc.game(BagCount=lambda i: 7 if i == linen else 0, TotalCount=lambda i: 7 if i == linen else 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    out = [(r.spell, r.times) for r in fc.ns.RecipeView.CanMake(state(professions=[(197, "Tailoring", 40, 75)])).values()]
    assert out == [(2963, 3)]                                 # 7 linen -> 3 bolts; no cloak without thread
```

- [ ] **Step 2: Run; expect failure. Implement `RecipeView.lua`, then the two pages. Run; expect pass.**
- [ ] **Step 3: Deploy and Owner check (in game).** On a character with a crafting profession: open `/fc`, Crafting. "What you can make right now" matches the profession window's craftable recipes. Open three recipes you know well and compare materials and counts with the game's own profession window, and the four skill numbers with the recipe's Wowhead page (use the Wowhead button). Report any mismatch with the recipe name.
- [ ] **Step 4: Commit** — `git commit -m "feat: recipe page and crafting front page"`

---

### Task 12: Profession page

**Files:**
- Create: `ForeverCompendium/UI/Pages/Profession.lua`, `ForeverCompendium/Core/ProfessionView.lua`
- Test: `tests/test_profession_view.py`

**Interfaces:**
- Consumes: `Path.*`, `Recipes.*`, `Sources.Nearest`, `Counts.Have`, `Prices.Cost`, `State.*`.
- Produces:
  - `ProfessionView.Build(skillLine, state) -> view` with `title`, `header` (`your skill: <skill> / <max>` or `You have not learned this profession`), `kind`, `steps` (rows `{text, sub|nil, spell|nil}`), `shopping` (rows `{item, name, need, have}` for the first craft step), `unknownLearn` (count of the profession's recipes with `learn == nil` that the character does not know), `trainers` (rows `{npc, name, where, map, x, y}` nearest first by `Sources.Nearest`), `gather` (for gathering kinds: rows `{name, skill, zones, colour}`), `label` (`from Classic, not rechecked` whenever rank names or gathering skills are shown)
  - Pages `"profession"` (id = skill line) and `"professions"` (index of all twelve, the character's own first with skill shown)
- Exact step text:
  - craft: `<from> → <to>   Make <crafts> × <recipe name>`
  - rank: `<at>   Visit a trainer for <name>`
  - trainer: `<at>   Visit a trainer: nothing you know gives skill here` with `sub` = `1 recipe has no recorded learning skill yet` or `<n> recipes have no recorded learning skill yet` when `unknownLearn > 0`, else nil
- The cost function passed to `Path` is `Prices.Cost` (first return value) only when `Prices.Available()` is true; otherwise it is a function returning 1 for every item ("fewest materials"). The page says which: `Cheapest by price` or `Cheapest by number of materials`.
- Gathering view: `gather` rows from `ns.Data.gather[skillLine]`, each with the zones of its node object (from `ns.Data.sources` of the gathered item or the object's own zone counts in `Places`), `colour` by the usual four bands taking `yellow = skill + 25`, `grey = skill + 100` (Classic gathering rule; covered by the label). Skinning shows `Skin beasts up to level <floor(skill / 5)>` (Classic rule, labelled) and no node list. Fishing shows `Fishing areas are not covered yet.`
- Page layout (from the spec sketch): header; `NEXT STEPS` (first three steps) with the shopping list under the first craft step; buttons `Full path 1-300`, `All recipes` (opens the crafting page filtered to this profession), `Trainers`. Footer Wowhead address: none.

- [ ] **Step 1: Write the failing tests**

```python
def test_next_steps_text_and_shopping(fc, state):
    fc.game(BagCount=lambda i: 12 if i == 2589 else 0, TotalCount=lambda i: 12 if i == 2589 else 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.ProfessionView.Build(197, state(professions=[(197, "Tailoring", 1, 75)]))
    assert v.header == "your skill: 1 / 75"
    assert v.steps[1].text == "1 → 26   Make 25 × Bolt of Linen Cloth"
    assert [(r.name, r.need, r.have) for r in v.shopping.values()] == [("Linen Cloth", 50, 12)]

def test_trainer_step_explains_missing_data(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.ProfessionView.Build(171, state(professions=[(171, "Alchemy", 10, 75)]))
    assert v.steps[1].text == "10   Visit a trainer: nothing you know gives skill here"   # recipes need 15 and 25
    assert v.steps[1].sub is None
    fc.lua.execute("FCData.recipes[2331].learn = nil")
    v = fc.ns.ProfessionView.Build(171, state(professions=[(171, "Alchemy", 10, 75)]))
    assert v.steps[1].sub == "1 recipe has no recorded learning skill yet"

def test_not_learned(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.ProfessionView.Build(197, state(professions=[]))
    assert v.header == "You have not learned this profession" and len(v.steps) == 0

def test_gathering_rows(fc_gather, state):
    v = fc_gather.ns.ProfessionView.Build(186, state(professions=[(186, "Mining", 70, 75)]))
    assert v.kind == "gather" and v.label == "from Classic, not rechecked"
    rows = [(r.name, r.skill, r.colour) for r in v.gather.values()]
    assert rows == [("Copper Vein", 1, "green"), ("Tin Vein", 65, "orange")]
```

(`fc_gather` loads a hand-written fixture with `gather[186] = {{name="Copper Vein", skill=1}, {name="Tin Vein", skill=65}}`. Copper at skill 70: yellow 26, green 63, grey 101, so green.)

- [ ] **Step 2: Run; expect failure. Implement the view, then the pages. Run; expect pass.**
- [ ] **Step 3: Deploy and Owner check (in game).** Open your profession's page: skill and maximum match the game; the first step names a recipe you can actually make and that is orange or yellow in the profession window; `Full path` scrolls to 300 or ends at a plain trainer line; `Trainers` lists a trainer you recognise. On a character with a gathering profession, the list shows nodes with zones.
- [ ] **Step 4: Commit** — `git commit -m "feat: profession page with next steps and gathering"`

---

### Task 13: "You are here" strip, suggested row, show on map

**Files:**
- Create: `ForeverCompendium/UI/Strip.lua`, `UI/SuggestRow.lua`, `ForeverCompendium/Core/Waypoint.lua`
- Modify: `UI/Pages/Home.lua` (the `Suggested` page: the suggested row as large cards, then favourites and recents), `UI/Pages/Recipe.lua` and `UI/Pages/Profession.lua` (show the `Show on map` buttons)
- Test: `tests/test_waypoint.py`

**Interfaces:**
- Consumes: `Suggest.For`, `Suggest.Strip`, `State.OnChange`, `ns.UI.Open`.
- Produces:
  - `Waypoint.Plan(hasTomTom, canUserWaypoint) -> "tomtom"|"blizzard"|"mapOnly"` (game-free decision)
  - `Waypoint.Show(map, x, y, label)`: opens the world map on `map` (`OpenWorldMap(map)`); by plan, `TomTom:AddWaypoint(map, x, y, { title = label, from = "Forever Compendium" })`; or `C_Map.SetUserWaypoint(UiMapPoint.CreateFromCoordinates(map, x, y))` then `C_SuperTrack.SetSuperTrackedUserWaypoint(true)` when `C_Map.CanSetUserWaypointOnMap(map)`; every call inside `pcall`; on failure print `Could not place a map pin for <label>.`
- Strip: one line across the top of the page area; entries from `Suggest.Strip(State.Get())` separated by a thin divider; entries with a `page` are clickable; text that does not fit is cut with an ellipsis, never wrapped. Suggested row: up to three chips under the strip from `Suggest.For`. Both redraw on `State.OnChange` only while the window is shown.

- [ ] **Step 1: Write the failing test**

```python
def test_waypoint_plan(fc):
    P = fc.ns.Waypoint.Plan
    assert [P(True, True), P(True, False), P(False, True), P(False, False)] == \
        ["tomtom", "tomtom", "blizzard", "mapOnly"]
```

- [ ] **Step 2: Run; expect failure. Implement. Run; expect pass.**
- [ ] **Step 3: Deploy and Owner check (in game).** The strip shows your zone, level, and professions; walk into another subzone and it updates within a second; open your profession window and the first suggestion becomes that profession; pin a recipe you lack materials for and the strip gains a `Need:` entry that opens the recipe; `Show on map` on a vendor opens the map on the right zone with a pin, and TomTom's arrow points at it. Disable TomTom and Auctionator, `/reload`: everything still works, with a map pin and no prices.
- [ ] **Step 4: Commit** — `git commit -m "feat: You are here strip, suggested row, show on map"`

---

### Task 17: Data for creature and zone pages

Added by the owner on 2026-11-26 ("the guide should be like a wiki, everything is clickable ... it shows the level of that creature, where it's located, and its chances of dropping it ... you can click on Blasted Lands ... directions based on where I am"). Runs after Task 10 and before Task 18.

This task extends the build tools so the data pack can answer: what is this creature (level, kind), what does it drop, sell, or teach among the items the pack knows, what is in this zone, and where is this zone in the world.

**Files:**
- Modify: `tools/fc_tools/sources.py`, `tools/fc_tools/build.py`
- Regenerate: `ForeverCompendium_Data/*`, `tests/fixtures/data_small.lua`
- Test: `tests/test_sources_build.py`, `tests/test_pack.py`

**Pack format additions** (all additive; nothing existing changes):

```lua
FCData.npcs[npcID].min = 52          -- level range, from ForeverDB npc {name, subtitle, minLv, maxLv, rank}
FCData.npcs[npcID].max = 54
FCData.npcs[npcID].rank = 1          -- 1 elite, 2 rare elite, 3 boss, 4 rare; omitted when 0 (normal)
FCData.npcs[npcID].sub = "Tailoring Supplies"   -- the subtitle, when ForeverDB has one
FCData.npcDrops[npcID] = { itemID, pct, itemID, pct, ... }   -- reverse of sources[*].drops, best chance first
FCData.npcSkins[npcID] = { itemID, pct, ... }                -- reverse of sources[*].skins
FCData.npcSells[npcID] = { itemID, ... }                     -- reverse of sources[*].vendors, ordered by item name
FCData.npcTrains[npcID] = skillLine                          -- reverse of trainers
FCData.maps[uiMap].rect = { minX, maxX, minY, maxY }         -- world rectangle from spf.Zones (zone maps only)
FCData.mapGather[uiMap] = { itemID, n, itemID, n, ... }      -- reverse of sources[*].zones, most nodes first
FCData.mapNpcs[uiMap] = { npcID, ... }                       -- pack NPCs with a spot on that map, ordered by name
```

Rules:
- The reverse tables are built only from entries already kept in the pack (the best-5 drop lists, the capped vendor lists), so a creature page never shows a drop that the item's own page does not.
- `maps` must contain every map named by any spot, any zone list, and any `mapNpcs` or `mapGather` key, plus each one's parent chain.
- A chance of 0 in a reverse table means "not recorded", as in `sources`.
- `build/report.md` gains a count for each new table.
- The fixture is regenerated with the same six recipes and gains the same tables.

- [ ] **Step 1: Write the failing tests.** With the hand-built `db` fixture in tests/test_sources_build.py (extend it: give npc 100 the ForeverDB row `{"Test Vendor", "General Goods", 5, 6, 0}`, and give map 1454 an `spf.Zones` rectangle of your choosing):

```python
def test_npc_levels_rank_and_subtitle(db):
    out = build_sources(db, {3371}, node_names=set())
    npc = out["npcs"][100]
    assert (npc["min"], npc["max"], npc["sub"]) == (5, 6, "General Goods") and "rank" not in npc

def test_reverse_tables_only_hold_kept_entries(db):
    out = build_sources(db, {2589, 3371}, node_names=set())
    kept = {d["npc"] for d in out["sources"][2589]["drops"]}
    assert set(out["npcDrops"].keys()) == kept
    assert all(flat[0] == 2589 for flat in out["npcDrops"].values())
    assert out["npcSells"][100] == [3371]

def test_map_tables(db):
    out = build_sources(db, {3371}, node_names=set())
    assert out["mapNpcs"][1454] == [100]
    assert out["maps"][1454]["rect"] == [MIN_X, MAX_X, MIN_Y, MAX_Y]   # the rectangle you gave map 1454
```

Add a test that a creature with rank 1 carries `rank == 1`. In tests/test_pack.py, against the real pack: every `npcDrops`, `npcSkins`, `npcSells`, `npcTrains` key exists in `npcs`; every item in `npcDrops`, `npcSkins`, `npcSells`, `mapGather` exists in `items`; every `mapNpcs` and `mapGather` key exists in `maps`; Peacebloom 2447 appears in `mapGather[1413]` (The Barrens, its best zone); at least 90% of maps that have `low` and `high` also have a `rect`.

- [ ] **Step 2: Run; expect failure. Implement. Run; expect pass.**
- [ ] **Step 3: Rebuild** (`.venv\Scripts\python.exe -m fc_tools.build`), regenerate the fixture (`--fixture tests/fixtures/data_small.lua --spells 2331,2329,2963,2387,3275,7418`), run the full suite (every existing test must still pass unchanged), and deploy.
- [ ] **Step 4: Commit** — `git commit -m "feat: creature and zone data for linked pages"`

---

### Task 20: Full database coverage

Added by the owner on 2026-11-26: "the full database is fine, I have the space on my computer and it can handle processing." Runs after Task 17 and before Task 18.

Until now the data pack held only what crafting touches: materials, products, the creatures and vendors behind them. The owner wants a true compendium, so the pack now covers every item and every creature the open database knows. The pack format does not change; there is simply far more in it.

**Files:**
- Modify: `tools/fc_tools/sources.py`, `tools/fc_tools/build.py`
- Regenerate: `ForeverCompendium_Data/*`, `tests/fixtures/data_small.lua`
- Test: `tests/test_sources_build.py`, `tests/test_pack.py`

**Changes to what the build puts in the pack:**
- **Items:** every item in ForeverDB's `item` table, plus every recipe material, product, and recipe item as before. `items[id] = { name, quality }` as now, plus `req = <required level>` when ForeverDB's item row has a required level above 0.
- **Sources:** `sources[id]` for every item that has any source. Drop lists keep the best 10 per item (was 5). Skinning lists keep the best 5. Vendor lists keep at most 40, as now. `vendorPrice`, `nodes`, `zones`, `world` as now.
- **Creatures:** every ForeverDB creature that has a name and at least one of: a map spot, a drop or skinning entry in ForeverDB, something it sells, a profession it teaches. Fields as Task 17 defined (`name`, `spots`, `min`, `max`, `rank`, `sub`).
- **Reverse tables, rule change from Task 17:** `npcDrops` and `npcSkins` are built from ForeverDB's complete `drop` and `skin` tables (every listed source, not only the entries kept in `sources`), best chance first, at most 30 items per creature, restricted to items that are in `items`. `npcSells` lists everything a vendor sells, ordered by item name, at most 60. `npcTrains` as before.
- **Zones:** `mapNpcs[uiMap]` lists the creatures with a spot on that map that sell, teach, or drop something, ordered by name, at most 200 per map. `mapGather` and `maps[...].rect` as Task 17 defined.
- **Fixture mode** (`--fixture`): scope is unchanged (only what the six recipes reference). The reverse tables in the fixture are restricted to creatures and items that are in the fixture.
- **Report** (`build/report.md`): counts for every table; the size of each data file and the total; and three measurements taken by loading the generated files in `lupa.lua51`: load time in seconds, memory in megabytes (`collectgarbage("count")` before and after), and the time of `Search.Find("lin", 30)` against the full pack (load the addon's Core files the way tests/conftest.py does).
- **Limits:** if loading takes more than 5 seconds or more than 200 MB in that measurement, stop and report instead of committing the data; the controller will decide how to split it.

- [ ] **Step 1: Write the failing tests.** In tests/test_sources_build.py, with the hand-built `db` fixture extended as needed:

```python
def test_all_items_are_included(db):
    out = assemble_items(db)            # whatever helper build.py uses to choose the item set
    assert set(db["item"].keys()) <= set(out)

def test_drop_lists_keep_ten(db):
    drops = build_sources(db, {2589}, node_names=set())["sources"][2589]["drops"]
    known = [d["pct"] for d in drops if d["pct"] > 0]
    assert len(drops) == 10 and known == sorted(known, reverse=True)

def test_npc_drops_come_from_the_complete_table(db):
    out = build_sources(db, {2589}, node_names=set())
    assert set(out["npcDrops"].keys()) == ALL_NPCS_DROPPING_2589      # including those outside the best 10

def test_creature_needs_a_reason_to_be_included(db):
    out = build_sources(db, set(db["item"].keys()), node_names=set())
    assert NAMELESS_NPC not in out["npcs"] and NPC_WITH_NO_ROLE_AND_NO_SPOT not in out["npcs"]
```

(Give the `db` fixture at least twelve creatures dropping item 2589 so the cap is exercised, one creature with no name, and one with a name but no spot and no role; replace the capitalised names with the fixture's own values.) In tests/test_pack.py, against the real pack: more than 25,000 items; `items[25].name == "Worn Shortsword"`; more than 10,000 creatures; every key of `npcDrops`, `npcSkins`, `npcSells`, `npcTrains` exists in `npcs`; every item id inside those tables exists in `items`; no drop list in `sources` has more than 10 entries; no `npcDrops` list has more than 30 items; no `mapNpcs` list has more than 200. Against the fixture: every creature and item id in its reverse tables exists in the fixture's `npcs` and `items`.

- [ ] **Step 2: Run; expect failure. Implement. Run; expect pass.**
- [ ] **Step 3: Rebuild, regenerate the fixture, take the three measurements, run the full suite** (every existing test must still pass; a test that pinned the old limit of 5 drops is the one kind of existing expectation you may update, and say so in the report), **and deploy.**
- [ ] **Step 4: Owner check (in game)** (append to the checklist under "Task 20"): the first time the Compendium window opens after login, note how long the game pauses; if it is more than about two seconds, say so.
- [ ] **Step 5: Commit** — `git commit -m "feat: full database coverage for items and creatures"`

---

### Task 18: Links, creature and zone views, directions

Added by the owner on 2026-11-26 (wiki-style linking). Runs after Task 17 and before Task 19.

Game-free modules that make every name on a page a link, and that build the content of the item, creature, and zone pages and of the hover card.

**Files:**
- Create: `ForeverCompendium/Core/Links.lua`, `ForeverCompendium/Core/EntityView.lua`
- Modify: `ForeverCompendium/Core/Sources.lua` (structured fields on each source), `ForeverCompendium/ForeverCompendium.toc`, `tests/conftest.py` (`state(...)` gains `zone_xy`), `tests/fixtures/data_sources.lua` (new fields below)
- Test: `tests/test_links.py`, `tests/test_entity_view.py`, additions to `tests/test_sources.py`

**Interfaces:**
- `Sources.For` entries gain these fields (existing fields and every `text` stay exactly as they are): `obj` (gather: the node object id); `maps = { uiMap, ... }` (gather: the maps named in the text, in the same order); `pct` (drop and skin; nil when not recorded); `level` (world).
- `Links.Parts(source) -> { {text, page|nil, id|nil}, ... }`: the source's text cut into pieces. Creature names link to `("npc", npcID)`, map names to `("zone", uiMap)`, recipe names to `("recipe", spellID)`. **The pieces' texts joined together must equal `source.text` exactly**, for every kind of source.
- `Links.To(page, id) -> {text, page, id}`: the display name of a link target: `recipe` gives the recipe name, `item` gives `Recipes.ItemName(id)`, `npc` the creature name, `zone` the map name, `profession` the profession name. A target the pack does not know gives `{ text = "not recorded yet" }` with no `page`.
- `EntityView.Item(itemID, state) -> view`: `title`; `known` (false, with `title = "Item <id>"`, when the pack has no record of the item); `have = { bags, bank }`; `haveText` = `Bags <n> · Bank <n>`; `sources` (every `Sources.For(itemID, state.zone)` entry, each with a `parts` field from `Links.Parts`); `madeBy` and `usedIn` (rows `{spell, name, profession}`); `price` = `Vendor: <Prices.Format(c)> each`, `Auctionator: <Prices.Format(c)> each`, or nil.
- `EntityView.Hover(itemID, state) -> { title, haveText, lines = { text, ... }, more }`: the first three source texts, and `more` = how many further sources there are (0 when none). An item with no sources has `lines = { "No source recorded yet" }` and `more = 0`.
- `EntityView.Npc(npcID, state) -> view|nil` (nil when the pack has no such creature):
  - `title`
  - `sub`: `Level 52-54`, or `Level 30` when min equals max; then ` · Elite`, ` · Rare elite`, ` · Boss`, or ` · Rare` for rank 1 to 4; with the creature's subtitle in front when it has one (`Tailoring Supplies · Level 30`). When the pack has no level: `Level not recorded yet` (subtitle still in front if there is one).
  - `places` (rows `{map, name, x, y}`, one per spot)
  - `drops` and `skins` (rows `{item, name, pct, text}`; `text` is `45%`, `8.3%`, or `chance not recorded`, with the same rounding `Sources` uses)
  - `sells` (rows `{item, name, price}`; `price` is `Prices.Format` of the item's vendor price, or nil)
  - `trains` (profession name, or nil)
- `EntityView.Zone(uiMap, state) -> view|nil` (nil when the pack has no such map):
  - `title`
  - `sub`: `Levels 10-25 · Kalimdor`; either half is left out when not recorded (the continent is the name of the map's `parent`)
  - `here` (true when `state.zone.map == uiMap`)
  - `directions` (exact text below)
  - `gather` (rows `{item, name, n}`)
  - `npcs` (rows `{npc, name, role}`; `role` is `vendor` if the creature sells something, else `trainer` if it teaches, else `drops materials`; sorted by role in that order, then by name)
  - `center = { x = 0.5, y = 0.5 }`
- Directions:
  - the character is in that zone: `You are here.`
  - both zones have a `rect`, both have the same `parent`, and the character's map x and y are known: `<Zone> is <direction> of you, about <N> yards.` The character's world position comes from their own zone's rect and their map x, y: `worldX = maxX - y * (maxX - minX)`, `worldY = maxY - x * (maxY - minY)`. The target point is the centre of the target zone's rect. In world coordinates X grows to the north and Y grows to the west. `<direction>` is one of `north`, `north-east`, `east`, `south-east`, `south`, `south-west`, `west`, `north-west` (eight 45° sectors, each centred on its direction). `<N>` is the straight-line distance rounded to the nearest 100.
  - same `parent` but the position or a rect is missing: `<Zone> is on <continent>, the same continent as you.`
  - different `parent`: `<Zone> is on <continent>. You are on <your continent>.`
  - anything else missing (the character's zone unknown, no parent recorded): `No directions recorded yet.`
- No function raises when `ns.Data` is nil; views are nil or empty as described.

**Fixture additions** (`tests/fixtures/data_sources.lua`; keep everything already there):
- `D.maps[13] = { name = "Eastern Kingdoms" }`; `D.maps[1429].rect = { -10000, -8000, -1000, 1000 }`, `.low = 1`, `.high = 10`; `D.maps[1431].rect = { -12000, -10000, -1000, 1000 }` (so Duskwood lies due south of Elwynn Forest); `D.maps[20] = { name = "Kalimdor" }`; `D.maps[1413] = { name = "The Barrens", parent = 20, low = 10, high = 25 }`.
- `D.npcs[1]` gains `min = 30, max = 30, sub = "Tailoring Supplies"`.
- A new creature `D.npcs[7] = { name = "Fel Interloper", min = 52, max = 54, rank = 1, spots = { { 1431, 0.4, 0.6 } } }` and a new item `D.items[15] = { name = "Test Felcloth", quality = 2 }` with `D.sources[15] = { drops = { { npc = 7, pct = 12.5 } } }`.
- `D.npcDrops = { [4] = { 12, 45 }, [5] = { 12, 8.25 }, [6] = { 12, 0 }, [7] = { 15, 12.5 } }`, `D.npcSkins = { [4] = { 13, 10 }, [5] = { 13, 9.5 } }`, `D.npcSells = { [1] = { 10 }, [2] = { 10 }, [3] = { 10 }, [6] = { 14 } }`, `D.npcTrains = { [2] = 197 }`, `D.mapGather = { [1429] = { 12, 41 }, [1431] = { 12, 12 } }`, `D.mapNpcs = { [1429] = { 1, 2 }, [1431] = { 7, 3 } }`.

- [ ] **Step 1: Write the failing tests**

```python
def test_parts_join_back_to_the_text_for_every_kind(fc):
    for item in (10, 11, 12, 13, 14, 15):
        for s in fc.ns.Sources.For(item, fc.lua.table(map=1429, x=0.75, y=0.75)).values():
            parts = list(fc.ns.Links.Parts(s).values())
            assert "".join(p.text for p in parts) == s.text

def test_parts_link_targets(fc):
    linked = lambda s: [(p.text, p.page, p.id) for p in fc.ns.Links.Parts(s).values() if p.page]
    assert linked(fc.ns.Sources.For(10, fc.lua.table(map=1429, x=0.75, y=0.75))[1]) == \
        [("Vendor Two", "npc", 2), ("Elwynn Forest", "zone", 1429)]
    assert linked(fc.ns.Sources.For(12, fc.lua.table(map=1429))[1]) == \
        [("Elwynn Forest", "zone", 1429), ("Duskwood", "zone", 1431)]
    assert linked(fc.ns.Sources.For(11, fc.lua.table())[1]) == [("Test Bolt", "recipe", 500)]
    assert linked(fc.ns.Sources.For(15, fc.lua.table())[1]) == [("Fel Interloper", "npc", 7)]

def test_links_to(fc):
    T = fc.ns.Links.To
    assert (T("npc", 7).text, T("zone", 1431).text, T("item", 12).text, T("recipe", 500).text, T("profession", 197).text) == \
        ("Fel Interloper", "Duskwood", "Test Ore", "Test Bolt", "Tailoring")
    assert T("npc", 999999).text == "not recorded yet" and T("npc", 999999).page is None

def test_item_view_and_hover(fc, state):
    fc.game(BagCount=lambda i: 3, TotalCount=lambda i: 7)
    v = fc.ns.EntityView.Item(12, state(zone_map=1429))
    assert (v.title, v.haveText, v.known) == ("Test Ore", "Bags 3 · Bank 4", True)
    assert [s.kind for s in v.sources.values()] == ["gather", "drop", "drop", "drop", "world"]
    assert v.sources[1].parts is not None
    h = fc.ns.EntityView.Hover(12, state(zone_map=1429))
    assert len(h.lines) == 3 and h.more == 2 and h.lines[1].startswith("Gathered from Copper Vein")
    assert fc.ns.EntityView.Hover(11, state()).more == 0
    assert fc.ns.EntityView.Item(999999, state()).known is False

def test_npc_view(fc, state):
    N = fc.ns.EntityView.Npc
    v = N(1, state())
    assert (v.title, v.sub) == ("Vendor One", "Tailoring Supplies · Level 30")
    assert [(r.item, r.name) for r in v.sells.values()] == [(10, "Test Thread")]
    assert v.places[1].name == "Elwynn Forest"
    assert N(2, state()).trains == "Tailoring"
    assert N(6, state()).sub == "Level not recorded yet"
    f = N(7, state())
    assert f.sub == "Level 52-54 · Elite"
    assert [(r.item, r.name, r.text) for r in f.drops.values()] == [(15, "Test Felcloth", "13%")]
    assert N(6, state()).drops[1].text == "chance not recorded"
    assert N(999999, state()) is None

def test_zone_view_and_directions(fc, state):
    Z = fc.ns.EntityView.Zone
    v = Z(1431, state(zone=("Elwynn Forest", ""), zone_map=1429, zone_xy=(0.5, 0.5)))
    assert (v.title, v.sub, v.here) == ("Duskwood", "Eastern Kingdoms", False)
    assert v.directions == "Duskwood is south of you, about 2000 yards."
    assert [(r.item, r.n) for r in v.gather.values()] == [(12, 12)]
    assert [(r.npc, r.role) for r in v.npcs.values()] == [(3, "vendor"), (7, "drops materials")]
    assert Z(1429, state(zone_map=1429)).directions == "You are here."
    assert Z(1429, state(zone_map=1429)).sub == "Levels 1-10 · Eastern Kingdoms"
    assert Z(1431, state(zone_map=1429)).directions == "Duskwood is on Eastern Kingdoms, the same continent as you."
    assert Z(1413, state(zone_map=1429, zone_xy=(0.5, 0.5))).directions == "The Barrens is on Kalimdor. You are on Eastern Kingdoms."
    assert Z(1431, state()).directions == "No directions recorded yet."
    assert Z(999999, state()) is None
```

(12.5 rounds half up to `13%`, as `Sources` does. Elwynn's rect centre is world (-9000, 0) and Duskwood's is (-11000, 0): 2000 yards due south.) Add one direction test for each of the eight compass words, using made-up rects, and a test that every function returns nil or an empty view without error when `ns.Data` is nil.

- [ ] **Step 2: Run; expect failure. Implement. Run; expect pass.** Add both new files to the .toc after Core\Suggest.lua. Every existing test must still pass unchanged.
- [ ] **Step 3: Commit** — `git commit -m "feat: links, item, creature and zone views, directions"`

---

### Task 19: Linked pages and hover cards

Added by the owner on 2026-11-26 (wiki-style linking: "you hover over the icon for a needed mat ... it shows immediately where it comes from, how much is in my bag or bank ... You can click on Fel Interloper to bring up info on that, you can click on Blasted Lands ... and learn more about that"). Runs after Task 18 and before Task 11.

The UI pieces that make the Compendium read like a wiki: link text, item buttons with a hover card, and the item, creature, and zone pages. Every later page uses these widgets.

**Files:**
- Modify: `ForeverCompendium/UI/Widgets.lua`, `ForeverCompendium/UI/List.lua`, `ForeverCompendium/UI/Window.lua`, `ForeverCompendium/ForeverCompendium.toc`, `tests/lua/uistub.lua`
- Create: `ForeverCompendium/UI/HoverCard.lua`, `ForeverCompendium/UI/Pages/Item.lua`, `ForeverCompendium/UI/Pages/Npc.lua`, `ForeverCompendium/UI/Pages/Zone.lua`
- Test: additions to `tests/test_ui_smoke.py`

**Interfaces:**
- Consumes: `Links.Parts`, `Links.To`, `EntityView.Item`, `EntityView.Hover`, `EntityView.Npc`, `EntityView.Zone`, `State.Get`, `ns.UI.Open`, `ns.UI.RegisterPage`, `ns.UI.WowheadURL`, `ns.Theme`, `ns.Widgets`, `ns.List`.
- Produces:
  - `ns.Widgets.LinkText(parent, parts) -> frame` with `frame:SetParts(parts)`: lays the pieces out left to right on one line. A piece with a `page` is drawn in `Theme.color.accent` and opens `ns.UI.Open(page, id)` on click; a piece without one is plain text. Text that does not fit the frame's width is cut, never wrapped.
  - `ns.Widgets.Link(parent, page, id) -> frame`: a single link built from `Links.To(page, id)`.
  - `ns.Widgets.ItemButton(parent, itemID) -> frame` with `frame:SetItem(itemID)`: the item's icon and its name as a link. Hovering either shows the hover card for that item, leaving hides it, clicking opens the item page.
  - `ns.UI.HoverCard.Show(anchorFrame, itemID)` and `ns.UI.HoverCard.Hide()`: a small panel beside the anchor with the item's name, `haveText`, the `lines`, and `+<more> more: click to see all` when `more > 0`. It does not take the mouse (the player clicks the item, not the card), it never covers the anchor, and it is kept on screen.
  - Pages `"item"`, `"npc"`, `"zone"` registered with `ns.UI`.
- Wowhead addresses: `ns.UI.WowheadURL("npc", id)` gives `https://www.wowhead.com/forever/npc=<id>`. Zone pages have no Wowhead button.
- Page contents (every name is a link):
  - **Item:** header (icon, title, `haveText`, price); `WHERE TO GET IT` (one row per source: a `LinkText` of its parts, plus a `Show on map` button that stays hidden until Task 13 gives it an action, kept in `row.mapButton` with the source's `map`, `x`, `y`); `MADE BY` (recipe links with the profession name); `USED IN` (recipe links). An unknown item shows `Nothing recorded for this item yet.` Footer Wowhead address: the item.
  - **Creature:** header (title, `sub`); `WHERE` (zone links, each with a hidden `Show on map` button as above); `DROPS` and `SKINNING` (an `ItemButton` and the chance text); `SELLS` (an `ItemButton` and the price); `TEACHES` (a profession link). A section with nothing in it is left out. An unknown creature shows `Nothing recorded for this creature yet.` Footer Wowhead address: the creature.
  - **Zone:** header (title, `sub`); the `directions` line and a hidden `Show on map` button for the zone's centre; `GATHERING HERE` (an `ItemButton` and `<n> nodes`); `PEOPLE AND CREATURES` (creature links with their role). A section with nothing in it is left out. An unknown zone shows `Nothing recorded for this zone yet.`
- Colours, sizes, and fonts from `ns.Theme` only.

**Carried from Task 10's review (do these first; later tasks build on them):**
- `tests/lua/uistub.lua`: give each widget type its own method set (Frame, Button, EditBox, ScrollFrame, Texture, FontString, GameTooltip), so calling a method the real widget type does not have raises in tests; make `SetText` on a FontString or EditBox raise if `SetFont` (or `SetFontObject`) was never called on it; make `GetWidth`/`GetHeight` return 0 until a size is set. Fix whatever in the existing UI code this stricter stub exposes.
- `ns.List`: `SetItems` keeps the scroll offset when called again on a list that is already showing (clamped to the new length); a page that wants the top calls `list:ScrollToTop()`. Row labels call `SetWordWrap(false)`.
- Search: pressing Enter cancels the pending throttled search so it does not run twice.
- The Back button is hidden when there is no history.
Each of these gets a smoke test.

- [ ] **Step 1: Add the smoke tests** (through tests/lua/uistub.lua, with tests/fixtures/data_sources.lua loaded as the data): opening `item` 12, `npc` 1, `npc` 999999, `zone` 1431, and `zone` 999999 raises nothing and shows the view's title (or the not-recorded sentence); a `LinkText` built from `Links.Parts` of the vendor source for item 10 has exactly two clickable pieces, and firing a piece's click handler navigates there; an `ItemButton`'s enter handler shows the hover card with the item's name and `haveText`, and its leave handler hides it; clicking it opens the item page; walking item 15 → `Fel Interloper` → `Duskwood` → Back → Back ends on item 15.
- [ ] **Step 2: Run; expect failure. Implement. Run; expect pass.**
- [ ] **Step 3: Deploy and Owner check (in game)** (append to the checklist under "Task 19"): search for a material and open it: every creature and zone name is clickable; a creature page shows its level and where it is; a zone page shows directions that make sense from where you stand; hovering a material icon shows the card, and the card does not flicker or block clicks.
- [ ] **Step 4: Commit** — `git commit -m "feat: linked item, creature and zone pages with hover cards"`

---

### Task 16: Profession window helper

Added by the owner on 2026-11-26, after the plan was written. Runs after Task 13 and before Task 15.

The owner's words: "a pop up that comes up when you open up a profession window, that shows you what is the best and cheapest thing to skill up to make, how many you should make, and what the next recipe will be that's best for your levelling of the profession. With also an optional drop down or hover extension maybe or question mark button that shows more details like where to get each mat, what vendors or trainers have it, or what Auctionator says it is going for right now. And it should have a button that lets you craft what you need to make of that item until it's no longer useful and it moves to the next craft that actually provides skill up."

This is a small panel that sits beside the game's profession window. It is the second thing the addon may show without the player opening the Compendium window (the spec's rule against things opening by themselves has this exception by the owner's request): it appears only while a profession window is open and disappears when that window closes.

**Files:**
- Create: `ForeverCompendium/Core/HelperView.lua` (game-free), `ForeverCompendium/UI/ProfessionHelper.lua`
- Modify: `ForeverCompendium/Core/Game.lua`, `ForeverCompendium/Core/Init.lua`, `ForeverCompendium/ForeverCompendium.toc`, `tests/lua/uistub.lua`
- Test: `tests/test_helper_view.py`, additions to `tests/test_ui_smoke.py` and `tests/test_state.py`

**Interfaces:**
- Consumes: `Path.Next`, `Recipes.*`, `Counts.Missing`, `Counts.Have`, `Sources.For`, `Prices.Available`, `Prices.Cost`, `Prices.Format`, `State.Get`, `State.Known`, `State.Profession`, `State.OnChange`, `ns.UI.Open`, `ns.Widgets`, `ns.Theme`, `ns.DB`.
- Produces (`ns.Game`, each guarded like the existing wrappers):
  - `Game.Craft(spellID, count) -> boolean`: `C_TradeSkillUI.CraftRecipe(spellID, count)`; false when the function is missing or raises.
  - `Game.StopCraft()`: `C_TradeSkillUI.StopRecipeRepeat()` when it exists.
  - `Game.CanCraft() -> boolean`: `C_TradeSkillUI.CraftRecipe` exists.
  - `Game.ProfessionFrame() -> frame|nil`: the first of the globals `ProfessionsFrame`, `TradeSkillFrame`, `CraftFrame` that exists and `IsShown()`.
- Produces (`ns.HelperView`, game-free):
  - `HelperView.Build(skillLine, state) -> view|nil`. Nil when `ns.Data` is nil or the character does not have the profession.
  - `view.title`: `<Name> <skill> / <max>`
  - `view.costMode`: `"price"` when `Prices.Available()`, else `"count"`; the cost function follows the "Levelling path cost rule" in context.md.
  - `view.now`: the first step of `Path.Next(skillLine, skill, max, State.Known(skillLine), costOf)`, as:
    - craft step: `{ kind = "craft", spell, name, from, to, crafts, colour, canMake, craftCount, enchant, text, sub }` with `text = "Make <crafts> × <name>"`, `sub = "<from> → <to> · <colour> · you can make <canMake> now"`, `canMake` = how many crafts the bags allow (0 when any material is short for one craft), `craftCount = min(crafts, canMake)`. For an enchantment (`recipe.enchant`), `craftCount = 0` and `sub = "<from> → <to> · <colour> · cast it from the profession window"`.
    - rank step: `{ kind = "rank", text = "Visit a trainer for <name>" }`
    - trainer step: `{ kind = "trainer", text = "Visit a trainer: nothing you know gives skill here" }`
    - no steps at all (skill 300): `{ kind = "done", text = "Skill 300: nothing left to level" }`
  - `view.next`: nil, or `{ text }` for the second step: craft `Next: <crafts> × <name> (<from> → <to>)`; rank `Next: visit a trainer for <name>`; trainer `Next: visit a trainer`.
  - `view.details` (only for a craft step; else an empty table): one row per material for `crafts` crafts: `{ item, name, need, have, short, where, price }`. `have` is bags only. `where` is the text of `Sources.For(item, state.zone)[1]`, or `No source recorded yet`. `price` is `Vendor: <Prices.Format(c)> each` or `Auctionator: <Prices.Format(c)> each` from `Prices.Cost(item)`, or nil.
  - `view.total`: `Materials still to buy: <Prices.Format(sum of short × price)>` when every short material has a price; `Materials still to buy: some have no price` when some do not; nil when nothing is short.
- Produces (`ns.UI`): `ns.UI.Helper.Refresh()`, `ns.UI.Helper.Show()`, `ns.UI.Helper.Hide()`.
- Settings in `ns.DB()`: `helper = true` by default (the owner asked for it), `helperDetails = false`, `helperPos = nil`. `/fc helper` flips `helper` and prints `Profession helper is on.` or `Profession helper is off.`

**Panel behaviour** (`UI/ProfessionHelper.lua`):
- Shown when `State.Get().openProfession` is set, `ns.DB().helper` is true, and `HelperView.Build` returns a view. Hidden when the profession window closes. It loads the data addon the same way the main window does if it is not loaded yet.
- Position: anchored with its top-left to the top-right of `Game.ProfessionFrame()`, 8 pixels to the right. If that function returns nil, or once the player has dragged the panel, it uses `helperPos` (saved on drag, clamped to the screen).
- Contents, top to bottom: the title; a `?` button; the `now` text and sub line (the recipe name opens that recipe's page in the main window); a `Craft <craftCount>` button; the `next` text; a `Full path` link that opens the profession page; a small `x` that hides the panel until the next time a profession window opens.
- The `?` button shows or hides the details block (remembered in `helperDetails`): the details rows (`need` name, `have`/`need`, where, price) and the total line.
- Craft button: hidden when `Game.CanCraft()` is false or the step is not a craft step. Dimmed, with the line `Missing materials` under it, when `craftCount` is 0. On click it calls `Game.Craft(now.spell, now.craftCount)` and remembers that spell as "being crafted".
- Moving on: the panel rebuilds on every `State.OnChange`. If a spell is "being crafted" and the rebuilt `now.spell` is a different spell (or the step is no longer a craft step), it calls `Game.StopCraft()` once and clears the remembered spell, so crafting stops as soon as the recipe is no longer the best one and the panel already shows the next one. The player presses the button again for the next recipe: the game only lets an addon start crafting from a click.
- Sizes, colours, and fonts from `ns.Theme` only.

- [ ] **Step 1: Write the failing tests** (`tests/test_helper_view.py`)

```python
def test_helper_for_a_new_tailor(fc, state):
    fc.game(BagCount=lambda i: 12 if i == 2589 else 0, TotalCount=lambda i: 12 if i == 2589 else 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert v.title == "Tailoring 1 / 75" and v.costMode == "count"
    n = v.now
    assert (n.kind, n.spell, n.crafts, n.canMake, n.craftCount) == ("craft", 2963, 25, 6, 6)
    assert n.text == "Make 25 × Bolt of Linen Cloth"
    assert n.sub == "1 → 26 · orange · you can make 6 now"
    assert v.next.text.startswith("Next: ") and "Linen Cloak" in v.next.text and "(26 → " in v.next.text
    d = v.details[1]
    assert (d.name, d.need, d.have, d.short) == ("Linen Cloth", 50, 12, 38)
    assert d.where.startswith("Dropped by ") and d.price is None
    assert v.total == "Materials still to buy: some have no price"

def test_helper_with_nothing_in_bags(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    assert (v.now.spell, v.now.canMake, v.now.craftCount) == (2387, 0, 0)
    thread = [r for r in v.details.values() if r.item == 2320][0]
    assert thread.price == "Vendor: 10c each" and thread.where.startswith("Sold by ")

def test_helper_trainer_rank_and_missing_profession(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.HelperView.Build(171, state(professions=[(171, "Alchemy", 10, 75)], open=171))
    assert (v.now.kind, v.now.text) == ("trainer", "Visit a trainer: nothing you know gives skill here")
    assert len(v.details) == 0 and v.total is None
    assert fc.ns.HelperView.Build(197, state(professions=[])) is None

def test_helper_enchant_is_not_batch_crafted(fc, state):
    fc.game(BagCount=lambda i: 99, TotalCount=lambda i: 99, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(333, state(professions=[(333, "Enchanting", 1, 75)], open=333))
    assert v.now.enchant and v.now.craftCount == 0
    assert v.now.sub.endswith("cast it from the profession window")

def test_helper_price_mode_with_auctionator(fc, state):
    fc.lua.execute('Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function(id, item) return 120 end } } }')
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert v.costMode == "price"
    assert v.now.spell == 2387      # priced: 1 bolt (120) + 1 thread (vendor 10) beats 2 linen (240)
    bolt = [r for r in v.details.values() if r.item == 2996][0]
    assert bolt.price == "Auctionator: 1s 20c each"
    assert v.total.startswith("Materials still to buy: ") and "no price" not in v.total
```

Fixture facts these rely on (tests/fixtures/data_small.lua): Linen Cloth is item 2589 with drops only; Coarse Thread 2320 has vendorPrice 10; both Tailoring recipes are learned with the profession; the Alchemy recipes need skill 15 and 25; recipe 7418 is an enchantment learned with the profession. If a value disagrees with the fixture, the fixture is right: report it.

- [ ] **Step 2: Add tests for the new `ns.Game` wrappers** (missing API gives `false` / nil / no error; with stub functions present, `Game.Craft(2963, 6)` calls `C_TradeSkillUI.CraftRecipe` with exactly those two arguments and returns true; a raising stub returns false).

- [ ] **Step 3: Add UI smoke tests** (through tests/lua/uistub.lua): firing `TRADE_SKILL_SHOW` with a profession open shows the panel; `TRADE_SKILL_CLOSE` hides it; with `ns.DB().helper = false` it never shows; clicking the craft button calls `Game.Craft` with the view's spell and craft count; when the state then changes so `now.spell` differs, `Game.StopCraft` is called exactly once; the `?` button flips `helperDetails`; `/fc helper` flips the setting and prints the right line.

- [ ] **Step 4: Run; expect failure. Implement `HelperView.lua`, the `Game` wrappers, `UI/ProfessionHelper.lua`, the Init changes. Run; expect pass.**

- [ ] **Step 5: Deploy and Owner check (in game).** Open a profession window: the panel appears beside it and names a recipe that is orange or yellow in the game's own list; the count and "you can make" number are right for your bags; the `?` button shows each material with where to get it and a price; `Craft` makes that many and stops; when the recipe stops being the best one the panel moves to the next; closing the profession window hides the panel; `/fc helper` turns it off and on. Also note which profession window the game uses, and whether the panel sat beside it or appeared on its own.

- [ ] **Step 6: Commit** — `git commit -m "feat: profession window helper with craft button"`

---

### Task 14: Look and feel (deferred; needs the owner's pick)

Do this task last, after Tasks 16 and 15, when the owner is ready to review the look. It changes no behaviour.

**Files:**
- Create: `design/mockups/direction-a.html`, `direction-b.html`, `direction-c.html`
- Modify: `design/tokens.json`, `ForeverCompendium/UI/Theme.lua`
- Create (if the chosen look uses its own font): `ForeverCompendium/Fonts/<font>.ttf` and its licence file

- [ ] **Step 1: Invoke the `frontend-design:frontend-design` skill and build three directions.** Each mockup is one static HTML page showing the whole window at its real size with the left navigation, search box, "You are here" strip, suggested row, a recipe page, and a profession page, using real values from the built data. Hard limits, because the game can only draw these: flat rectangles, 1-pixel borders, solid or two-stop gradient fills, square icons, at most two font families (OFL-licensed), no blur, no drop shadows, no rounded corners larger than 4px.
- [ ] **Step 2: Owner picks.** Open the three files in a browser for the owner. Record the pick and any changes they ask for in `design/tokens.json` as `"chosen"` and `"notes"`.
- [ ] **Step 3: Update `design/tokens.json` and `UI/Theme.lua`** to the chosen values. `tests/test_theme.py` keeps the two in step. Adjust page layouts only where the chosen mockup differs from what was built.
- [ ] **Step 4: Run tests; deploy; Owner check (in game):** the window matches the chosen mockup.
- [ ] **Step 5: Commit** — `git commit -m "feat: chosen look"`

---

### Task 15: Whole-addon acceptance

**Files:**
- Create: `docs/checklists/project-1-acceptance.md`
- Modify: `README.md` (what it is, how to build, how to deploy, where data comes from, licences and credits)

- [ ] **Step 1: Run the full test suite** — `.venv\Scripts\python.exe -m pytest -q`. Expected: all pass.
- [ ] **Step 2: Write the acceptance checklist** as a file the owner ticks: every Owner check from Tasks 1, 10, 11, 12, 13 in one list, plus: nothing from the addon is on screen after login except the minimap button; no chat lines appear unless `/fc` was typed; with `/console scriptErrors 1` an hour of normal play produces no error naming `ForeverCompendium`; opening the window in combat works; a level 1 character with no professions sees the strip, `Browse all recipes`, and no errors.
- [ ] **Step 3: Owner runs the checklist.** Each failure becomes a fix with a test where the fault is in a game-free module.
- [ ] **Step 4: Commit** — `git commit -m "docs: acceptance checklist and README"`

---

## Task order (amended 2026-11-26)

The owner added the profession window helper (Task 16) and wiki-style linking (Tasks 17 to 19) while the plan was running. Run order: 1 to 10, then 17, 20 (full database, added the same day), 18, 19, then 11, 12, 13, then 16, then 15. Task 14 (look) stays deferred until the owner asks. Tasks 11, 12, 13, and 16 render every item, recipe, creature, zone, and profession name through the link widgets of Task 19.

## Not in this plan

- Project 2: craft request alert, quick reply, trading help pages.
- Project 3: dungeon maps, routes, where you are in a dungeon (Forever Dungeon Routes' MIT data may be reused with credit).
- Counts from alts and mail (Syndicator), sub-recipe expansion in shopping lists, languages other than English.
- Pages explaining Forever's new profession systems (campsites, blueprints, Legacy). They are hand-written and the spec requires them verified in game first.
