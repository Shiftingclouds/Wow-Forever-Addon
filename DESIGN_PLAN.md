# Design Implementation Plan: the Suggested page ("Night Sky")

> **Status (2026-12-21): design chosen; the shared pieces are built (steps 2, 3, 4 and the switch of step 8). The three pop-ups use them (the panel beside the profession window, the hover card and the address box; draft: `design/mockups/profession-popup/index.html`); no page does yet.** The moving effects have only run in the tests' stand-in for the game: step 1, the owner's look at them in the game, is still to come. The earlier plan, for the Black Glass look, is kept in `docs/superpowers/plans/2026-11-29-black-glass-look.md`.

## Summary

- **Scope:** the Suggested page and the window around it (title bar, menu, bottom strip). Other pages keep their layout for now.
- **Target:** `ForeverCompendium/UI/Pages/Home.lua`, `UI/Window.lua`, `UI/Strip.lua`, `UI/Widgets.lua`, `UI/DungeonMap.lua`, `UI/Theme.lua`, `design/tokens.json`.
- **Winner:** F, the owner's mix of A (stars, menu bars), B (rainbow on hover), C (big pictures) and E (painting rising out of its card), refined over four rounds.
- **Reference:** `design/mockups/suggested/index.html`. Open it in a browser. Sizes, colours and speeds are in `look.css` there; where this plan and that page disagree, the page wins.
- **What the owner asked for, in their words:**
  - "Love the star background"; "I love how big the icons are"
  - "I want the compendium to always be in color"
  - the trim should "shift and move like LED lights do when set to rainbow, they move along the edges"
  - "I would like the rainbow to roll over the icon, in waves, instead of the whole thing shifting as a whole"
  - "The dungeon page should on its main already show the map youre in, and the below sections should shrink down to make room for it. With the ability to expand them back."
  - small letters "more mystical but still readable"

## Before building

1. **Join the two versions.** Done on 2026-12-21: the newer source is in this repository, and every file named below means that version.
2. **Try the two risky effects in the game** (step 1 below). Everything else is ordinary drawing.

## Implementation steps

### 1. Prove the moving colours (throwaway test, never released)

**Not done.** The pieces of step 4 were built first, each with a plainer fallback; the panel beside the profession window uses them now, so look at them there.

One frame with one painted icon, one item icon and one card edge, checked in the game by the owner.

- **Rainbow rolling over an icon.** Cut the icon into about 12 upright slices with `SetTexCoord`. Draw each slice with `SetDesaturated(true)` and `SetGradient("HORIZONTAL", colourA, colourB)` (two `CreateColor` values), and move the colours along the slices in `OnUpdate`. Fade the slices in over the full-colour icon at 80%.
  - The mock-up's wave is tilted. Slices give an upright wave; that is acceptable.
  - Vertex colours can only darken. If the result is dull, add a second copy with `SetBlendMode("ADD")` at low strength.
- **Glow.** A soft, blurred silhouette of each painted icon, made in advance, drawn behind it and coloured the same way. All item icons share one soft square.
- **Running trim.** A rainbow strip picture whose size is a power of two, loaded with `"REPEAT"` wrapping (as built, the strip holds the rainbow eight times over, so nothing has to wrap). One texture per edge; slide its texture coordinates so the colours travel clockwise. The upright edges use the eight-value `SetTexCoord` to turn the strip. Corners are small rounded pieces tinted to match the strip where they meet it.
- **If either fails:** tint the whole icon through the rainbow smoothly, or give the edge a still rainbow. Show the owner before going on.

### 2. Pictures and fonts

- [x] `tools/fc_tools/night.py` writes `ForeverCompendium/Art/Night/`: two star-field skies (from `design/mockups/suggested/art/make-sky.mjs`), the rainbow strip, corner pieces, the glows, filled and hollow stars.
- [x] The title "Forever Compendium" as one picture with star-filled letters.
  - Use the subfolder. `art.py` deletes any `.tga` directly in `Art/` that it did not make.
- [ ] Re-export `valley` at 1024 by 512: at 192 high, the present 512 by 256 has little to spare on larger window sizes. The painted icons are 64 wide, enough for the 56 shown. Not done: kept at its present size, which looks sharp in the drawings; decide after seeing it in the game.
- [x] Add Almendra Bold, Philosopher Regular and Philosopher Bold, with both licence texts, to `ForeverCompendium/Fonts/`.
- [ ] New files need a full game restart, not `/reload`.

### 3. Theme

- [x] Add a sixth theme, **Night Sky**, to `design/tokens.json` and `UI/Theme.lua` together, and make it the default. Switch existing players to it once; a later choice in Settings sticks.
- [x] Skies, trims, glows and the shimmer belong to Night Sky only. The other five themes get the new layout in their own colours. High Contrast stays free of pictures behind text.
- [x] Languages the new fonts do not cover fall back to the game's font through `Widgets.Font`, as now. Philosopher also covers Russian, so Russian needs the fallback for headings only.

| Token | Value | Use |
|---|---|---|
| `bg` | `#05040a` | window |
| `panel` | `#0b0a13` | cards without a sky |
| `text` / `textDim` | `#f5f3fc` / `#b9b5d3` | |
| `accent` | `#b3abff` | progress, focus |
| link | `#c3c9ff` | names |
| `border` | `#2a2650`; lists `#37317a`, tiles `#3b3580` | |
| main button | `#8054f0` to `#5227c4`, edge `#d5c6ff`, white text | one per page |
| missing tag | text `#ffb3c8`, edge `#ff7fa3`, fill `#38102a` | "Need 2 more" |
| missing name | `#ffe9b0` | "Red Dye" |
| star: have / lack | `#ffe08a` filled / `#ff8fae` hollow, dashed | |
| main button: pressed / shadow under its letters | `#4a22b4` / `#1d0a5e` | |
| progress bar, the empty part | `#241f45` | |
| rainbow | `#ff6f9c #ffab5e #ffe27a #7fe6a4 #6cc0ff #b48bff` | trims |

Sizes: window 960 by 680, title bar 50, menu 188, bottom strip 46, card corners 10. Text 13 to 15. Titles 36 (zone), 31 (dungeon), 28 (recipe); headings 20 to 22.

### 4. Shared pieces (`UI/Night.lua`)

- [x] `Widgets.GlowIcon(parent, size, beat)`: full colour at rest, rolling rainbow and glow while its row, card or button is pointed at. Beat: 1.1 s in the menu, 1.5 s elsewhere.
- [x] `Widgets.Trim(frame, thickness, always)`: the running edge. 2 px on the top card, always running; 2.25 px on a pointed-at tile (the owner asked for it a little thinner than the first 3 px, 2026-12-21); 2 px on cards and menu bars. `trim:Rest(on)`: 1 px and still, for a switch that is on; it runs when pointed at.
- [x] `Widgets.Sky(frame, "lit" | "dim", x, y)`: a card with its part of the star field.
- [x] `Widgets.MainButton`: the violet button. It has a small size for a row of ordinary buttons. `RedButton` is gone (2026-12-24).
- [x] `Widgets.NeedTag` and `Widgets.Star`: hollow stars (at most three) and "Need N more".
- [x] `Widgets.Tile`: picture, name (two lines at most), kind.
- [x] One shared clock (`Widgets.Clock`) drives every effect and stops when nothing visible is moving.

### 5. The window (`UI/Window.lua`, `UI/Strip.lua`)

- [x] Default and smallest size become 960 by 680 (from 880 by 580). Check that 110% and 125% still fit the owner's screen; if not, limit the size to the screen.
- [x] Title picture, round search box and round Close button. The thin rainbow under the title runs only while the title bar is pointed at.
- [x] Menu entries become star-field bars with 32 px icons. The selected bar is brighter, has a soft light round it and a small star.
- [x] "Explore" and "Library" in title lettering, coloured letter by letter with colour codes, one slow pass every 5 s.
- [x] Bottom strip: a picture, name and number for the place, level and each profession, each in its own colour.
- [x] Move the data source line (`Recipes.Footer`) from under the menu to the foot of Settings.

### 6. The page (`UI/Pages/Home.lua`)

- [x] **Top card, in a zone:** zone name, how many materials are here with up to three links, "Nearby farms" and "Zone guide". The painting stands 37 px above the card and stays inside the window. Pointed at, its edge fades through the colours in 2.4 s; it never flashes.
- [x] **Top card, recipe pinned:** item, name, "Pinned: making 4", a star per material. Below it the next thing to get: its picture, name in title lettering, the need tag, then seller, zone and price, each with a small picture. The main button keeps its present labels (Show on map, How to make, Find farms, View recipe, View item).
- [x] **Profession cards:** 56 px picture, name, skill, what to make next, progress bar. Take the next step from `ProfessionView.Steps`, which the profession helper also uses, so the two agree.
- [x] **Favourites and Recent:** tiles, three across and two down at the smallest size, more when the window is larger. "View all" opens the rest.
- [x] Hint line "Choose a recipe and pin it...": only in a zone with nothing pinned.

### 7. The map on top, in a dungeon (`Home.lua`, `UI/DungeonMap.lua`)

- [x] Use the existing `DungeonMap`. Add **cropping**: find the box around the floor's pictures, route and stops, add a margin, and scale that to the card. The route, the stops and the game's position layer must all use the same crop.
- [x] Use the top-down floor pictures here when the data pack has them. `DungeonMap` prefers the game's drawn map today, and that is not what the owner chose.
- [x] Heading: dungeon and floor, then the next instruction in one line. Buttons: "Full guide" (main; today's "Dungeon map") and "I'm lost".
- [x] The next boss is gold with "Next:" before its name; others are violet with their number.
- [x] Professions fold to 48 px bars, Favourites and Recent to rows of small pictures that show their name when pointed at. The button on the card's lower edge reads "Show the sections below" or "Bigger map". Remember the choice; start with the big map.
- [x] The player's dot is drawn only by the game. Where it cannot be, keep the present sentence and never guess.

### 8. Settings

- [x] Add "Moving colours: on / off". Off stops every effect in this plan and leaves still colours.
- [x] Add the data source line.

### 9. Records

- [x] `README.md`: the look, the new fonts and their licences (`tests/test_credits.py` checks this).
- [x] `CREATIVE_DIRECTION.md`: replace the solid black ground, the red button and the ice blue with the rules in `DESIGN_MEMORY.md`.

## Decided by the builder, for the owner to overrule

- **Inside a dungeon the map wins over a pinned recipe.** The pin comes back on leaving, and the bottom strip still shows what it needs. (Today the pin wins everywhere.)
- Night Sky is a theme, so the older looks stay available.
- A switch to turn the moving colours off.

## Required states

- **Nothing saved:** the empty lists keep their sentence and button ("Browse recipes", "Find a farm") on the star field.
- **All materials ready:** every star filled, "All materials are in your bags", no need tag.
- **Many materials:** up to eight stars; beyond that the bar and the count only.
- **Three professions:** three narrower cards in one row.
- **A dungeon without floors in the data pack:** the zone-style card with the gate painting.
- **A place with no known materials:** "Find a farming spot", as now.
- **Data addon missing:** the present message, no top card.
- **Item picture still loading:** the present placeholder; it must not glow.

## Accessibility checklist

- [x] No text under 13. Lowest contrast in the mock-up is 4.7:1 (white on the violet button); keep it at 4.5 or more. On the lit sky's brightest cloud only the colours listed above `Widgets.Sky` in `UI/Night.lua` reach that; `accent`, `starLack`, `bad`, `orange` and `green` do not, so words in those colours stay off the lit sky.
- [ ] Missing and ready always carry words or numbers and a different star shape, not colour alone.
- [ ] Nothing flashes: colours move smoothly, and the large painting only fades.
- [ ] Every effect stops with "Moving colours: off".
- [ ] Every folded picture shows its name when pointed at.

## Testing checklist

- [x] Existing tests that will need new expectations: `test_wrap_and_resize`, `test_pinned_crafting`, `test_field_guide`, `test_painted_art`, `test_dungeon_ui`, `test_look`, `test_themes`, `test_theme`, `test_ui_smoke`, `test_credits`.
- [x] New tests: the four situations; nothing outside its card at 960 by 680 and at a large size; cropping puts the route, stops and pictures in the same place; the fold button and its memory; effects stop when hidden or switched off.
- [x] `tests/lua/uistub.lua` has `SetGradient`, `CreateColor` and `UIStub.Tick`, which lets time pass.
- [ ] In the game: both effects, the frame rate with the window open, the fonts, the painting above its card, the position dot on a cropped map, window sizes 90% to 125%.

## Not to be added to the repository

The floor picture seen during the design was put together from the game's own files. The addon only refers to those files by number; never commit copies. The kept mock-up shows the route without it.

---

*Generated by Design Variations plugin*
