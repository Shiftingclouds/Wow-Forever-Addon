# Project 1 acceptance checklist

## Task 1: addon loads

- [ ] Log in, type `/console scriptErrors 1` once, then `/fc`. Expected: chat shows `Forever Compendium 0.1.0`, no error window.

## Task 10: window shell

Note: `/fc` now opens and closes the window instead of printing the version (Task 1's line above is superseded).

- [ ] `/fc` opens the window; it is centred the first time and looks like the default theme's frame (flat dark panels, 1-pixel borders, left navigation `Suggested`, `Crafting`, `Professions`, `Favourites`, `Recent`, search box top right, footer line with the data build). No error window.
- [ ] Drag the window by its title bar, `/reload`, `/fc`: it is where it was left.
- [ ] Escape closes it (when the search box has the cursor, the first Escape leaves the box, the second closes the window).
- [ ] The key binding appears under Options > Keybindings > (AddOns) > Forever Compendium as `Open or close the Compendium`; bind a key; the key opens and closes the window.
- [ ] The minimap button opens and closes the window; dragging it moves it around the minimap; after `/reload` it is where it was left. The AddOns compartment entry (the addon list button by the minimap) also opens and closes it.
- [ ] Typing `linen` in the search box lists results (Linen Cloth, Bolt of Linen Cloth, ...); `/fc linen` opens the same results. Clicking a result shows `This page is not built yet.` (the recipe and item pages come in later tasks) and no error.
- [ ] `Crafting` and `Professions` show `This page is not built yet.`; `Suggested` shows the Favourites and Recent lists.
- [ ] Disable `ForeverCompendium_Data` in the AddOns list, reload, `/fc`: the window shows only `The data addon (ForeverCompendium_Data) is not installed or is turned off. Enable it in the AddOns list and reload.`, no navigation or search box, and no error. Re-enable it afterwards.
- [ ] Wowhead addresses: open `https://www.wowhead.com/forever/spell=2331` (a recipe: Minor Mana Potion) and `https://www.wowhead.com/forever/item=2589` (an item: Linen Cloth) in a browser; each opens the right page. If the pattern is wrong, report it (it is built in one place, `ns.UI.WowheadURL` in UI/Link.lua, and Tasks 11 and 12 use it).
- [ ] (Carried from the Task 8 review, which could not verify it in the game.) The open profession window is recognised: open a profession window (for example Tailoring or First Aid), then `/fc`. No UI shows the open profession yet, so for now only check there is no error; the visible check (the profession page and "You are here" strip pick the open profession) is made when Tasks 11 and 12 add those pages.
- [ ] (Carried from the Task 8 review.) First Aid and Cooking are listed among the character's professions: on a character that has learned both, check they appear when the Professions page (Task 12) exists; for now `/fc` gives no error on that character.

## Task 20: full database coverage

- [ ] The first time the Compendium window opens after login, note how long the game pauses while the data addon loads (the pack now holds about 27,000 items and 11,000 creatures). If it is more than about two seconds, say so.

## Task 19: linked item, creature and zone pages, hover cards

- [ ] Search for a material (for example `linen`) and open it: every creature and zone name on the item page is clickable (drawn in the accent colour) and opens its page.
- [ ] A creature page shows its level (and elite, rare or boss when it is one) and where it is (zone links).
- [ ] A zone page shows directions that make sense from where you stand (`You are here.`, a compass direction and distance on the same continent, or which continent it is on).
- [ ] Hovering a material's icon or name shows the card (name, bags and bank count, up to three sources, `+N more: click to see all`); the card sits beside the item and does not cover it, stays on screen near the screen edges, does not flicker, and does not block clicks; clicking the item opens its page.
- [ ] Item, creature, zone, Back, Back: you end where you started. The Back button is hidden on the first page you open.
- [ ] The Wowhead button on a creature page gives `https://www.wowhead.com/forever/npc=<id>`; open it in a browser and check it is that creature. Zone pages have no Wowhead button.
- [ ] Long names in source lines are cut at the edge of the window, never wrapped onto a second line. No error window anywhere.

## Task 11: recipe page and crafting front page

- [ ] On a character with a crafting profession: open `/fc`, Crafting. "What you can make right now" matches the profession window's craftable recipes. Open three recipes you know well and compare materials and counts with the game's own profession window, and the four skill numbers with the recipe's Wowhead page (use the Wowhead button). Report any mismatch with the recipe name.

## Task 12: profession page

- [ ] Open your profession's page: skill and maximum match the game; the first step names a recipe you can actually make and that is orange or yellow in the profession window; `Full path` scrolls to 300 or ends at a plain trainer line; `Trainers` lists a trainer you recognise. On a character with a gathering profession, the list shows nodes with zones.

## Task 13: "You are here" strip, suggested row, show on map

- [ ] The strip shows your zone, level, and professions; walk into another subzone and it updates within a second; open your profession window and the first suggestion becomes that profession; pin a recipe you lack materials for and the strip gains a `Need:` entry that opens the recipe; `Show on map` on a vendor opens the map on the right zone with a pin, and TomTom's arrow points at it. Disable TomTom and Auctionator, `/reload`: everything still works, with a map pin and no prices.
- [ ] Clicking your zone on the strip opens the zone page, and a profession opens its page; a long subzone name is cut with an ellipsis on one line, never wrapped. The `Suggested` page shows the same suggestions as large cards above Favourites and Recent.
- [ ] `Show on map` on a creature page, a trainer (profession page, Trainers), a material's vendor (recipe page), and a zone page (pins the zone's centre; the button does not cover the header text). In combat, `Show on map` still sets the pin and says `Open your map to see the pin for <name>.` With TomTom on, the waypoint is not kept after `/reload` and TomTom prints no chat line for it. With TomTom off, on a map where the game allows no pin, the map still opens and says `Could not place a map pin for <name>.` After using `Show on map` a few times, fight something and use the map: no "blocked action" or "interface action failed" message names Forever Compendium.
- [ ] `/fc minimap` hides the minimap button and says `Minimap button is hidden.`; `/reload` and it stays hidden; `/fc minimap` again shows it and says `Minimap button is shown.`
- [ ] The Fishing page shows `Fishing areas are not covered yet.` without the `from Classic, not rechecked` label.

## Task 16: profession window helper

- [ ] Open a profession window: the panel appears beside it and names a recipe that is orange or yellow in the game's own list; the count and "you can make" number are right for your bags; the `?` button shows each material with where to get it and a price; `Craft` makes that many and stops; when the recipe stops being the best one the panel moves to the next; closing the profession window hides the panel; `/fc helper` turns it off and on. Also note which profession window the game uses, and whether the panel sat beside it or appeared on its own.
- [ ] `Craft <n>` really starts crafting (the game calls `C_TradeSkillUI.CraftRecipe(spell, n)` from the click), with no "blocked action" or "interface action failed" message naming Forever Compendium. Clicking it in combat: note what the game does.
- [ ] Safe batches: `Craft <n>` makes at most as many as there are skill points left before the recipe stops being the best one, so it never wastes materials past that point. For a yellow recipe this is fewer than the `Make` total: the sub line then ends `crafts <n> at a time so none are wasted`, and you press `Craft` again for the rest. Check that the batch finishes, the panel updates, and pressing again continues.
- [ ] Stop function: the Mainline API documentation has no `C_TradeSkillUI.StopRecipeRepeat` (the helper only calls it, as a safeguard, if it exists). Type `/run print(C_TradeSkillUI.StopRecipeRepeat)` and note whether it prints `nil` or a function.
- [ ] An enchantment (Enchanting) shows `cast it from the profession window` and no `Craft` button.
- [ ] Buy a material from a vendor while the window is open: the `have/need` numbers and `you can make` change within a second.
- [ ] Drag the panel elsewhere: it stays there after closing and reopening the window and after `/reload`, and is never off screen. The `x` hides it until the profession window is opened again. Links on the panel (recipe names, materials, creatures, zones, `Full path`) open the Compendium window on that page; hovering a material shows its hover card.
- [ ] Switch to another profession while the window stays open (for example open Cooking from the spellbook): within a second the panel's title and recipe change to the new profession. Press `Craft` straight after switching: it must never craft a recipe of the previous profession (it redraws instead). Press `Craft` straight after a skill-up: the batch is the right size for the new skill.
- [ ] Open Mining's smelting window: while a smelting recipe is orange or yellow the panel names it with a `Craft` button; otherwise it says `Nothing to craft for skill here: gather instead.` with no `Craft` button and never tells you to visit a trainer for recipes. The bottom link reads `Where to gather` and opens the Mining page. The profession name in the panel's title opens its page. The panel sits at the same layer as the game's own windows (another game window opened over it covers it).
