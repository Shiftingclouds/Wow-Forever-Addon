# Forever Compendium: what to check in the game

Nobody who built this addon could start the game, so this list is how we find out whether it works. It takes about half an hour. Tick each box as you go.

If something does not match what the line says, write what happened next to the box (or keep notes by heading and step number). A screenshot helps a lot. Then carry on with the next line; one failure does not stop the rest. When you are done, tell Claude which steps did not match and what you saw instead.

Lines marked Optional only apply if the situation ever comes up while you play; do not go looking for it. The last section asks questions: please answer each, even when everything looks fine.

## Before you start

- [ ] Log in with the addon installed. Type `/console scriptErrors 1` in the chat box and press Enter. This makes the game show a box whenever an addon breaks, so we can see it. You only need to do this once. When you are finished with the list you can turn it off again with `/console scriptErrors 0`.
- [ ] Look at the screen right after logging in. The only thing from Forever Compendium on screen is the small minimap button. No window, no panel, no chat lines, no error box.
- [ ] Try to have these ready: a character with at least one crafting profession (Tailoring, Alchemy, Cooking and so on), ideally one with a gathering profession too (Mining, Herbalism), and a brand-new level 1 character with no professions. The addon `TomTom` (for map arrows) and `Auctionator` (for prices) are optional; one part of the list turns them off to check the addon copes without them.

## Opening and closing the window

- [ ] Type `/fc` and press Enter. The window opens in the middle of the screen the first time. It looks like a flat dark frame with thin borders. On the left are the buttons `Suggested`, `Crafting`, `Professions`, `Favourites` and `Recent`. A search box is at the top right, and a line at the bottom shows which game build the data was made for. No error box. (Older versions printed `Forever Compendium 0.1.0` in chat here; now `/fc` opens the window and prints nothing. The version line only shows if the window itself failed to load.)
- [ ] Type `/fc` again. The window closes.
- [ ] Drag the window by its title bar to a new spot, type `/reload`, then `/fc`. The window opens where you left it.
- [ ] With the window open, press Escape. The window closes. If the cursor is in the search box, the first Escape only leaves the box and the second closes the window.
- [ ] Open the game's Options, then Keybindings, then the AddOns section. There is an entry `Forever Compendium` with the action `Open or close the Compendium`. Give it a key. Pressing that key opens the window, and pressing it again closes it.
- [ ] Click the minimap button. The window opens; click it again and it closes. Drag the button around the edge of the minimap; it moves. Type `/reload`; the button is where you left it.
- [ ] Open the little list of addons beside the minimap (the AddOns compartment). The Forever Compendium entry opens and closes the window too.
- [ ] Type `/fc minimap`. The minimap button disappears and chat says `Minimap button is hidden.` Type `/reload`; it stays hidden. Type `/fc minimap` again. The button comes back and chat says `Minimap button is shown.`
- [ ] Turn off the addon called `ForeverCompendium_Data` in the game's addon list (at the character screen), log in and type `/fc`. The window shows only this message: `The data addon (ForeverCompendium_Data) is not installed or is turned off. Enable it in the AddOns list and reload.` There are no buttons on the left, no search box, and no error box. Turn the data addon back on afterwards.

## Searching

- [ ] Open the window and type `linen` in the search box. A list of results appears (for example Linen Cloth, Bolt of Linen Cloth). Clicking a result opens that page: recipes open a recipe page, items an item page, creatures a creature page, zones a zone page, professions a profession page. No error box.
- [ ] Close the window and type `/fc linen`. The window opens showing the same results as the search box gave.
- [ ] Click `Suggested`. You see a row of up to three large suggestion cards, with your Favourites and Recent lists below them. Click `Favourites` and `Recent` too: each shows its list, or a plain line saying it is empty.

## Item, creature and zone pages

- [ ] Search for a material such as `linen` and open it. Every creature name and zone name on the item page is coloured as a link and opens its own page when clicked.
- [ ] A creature page shows the creature's level (and says elite, rare or boss when it is one) and where it is, with zone names you can click.
- [ ] A zone page gives directions that make sense from where you are standing: `You are here.`, or a compass direction and distance when it is on the same continent, or which continent it is on.
- [ ] Hold the mouse over a material's icon or name. A small card appears showing its name, how many you have in bags and bank, up to three places to get it, and a line like `+N more: click to see all`. The card sits beside the item and does not cover it. It stays on the screen when the item is near the edge, does not flicker, and does not stop you clicking. Clicking the item opens its page.
- [ ] Open an item page, then a creature page from it, then a zone page from that. Press `Back` twice. You end on the item page where you started. The `Back` button is not shown on the very first page you open.
- [ ] On a creature page, click the `Wowhead` button at the bottom. A small box titled `Web address` shows the address, ready to copy (Ctrl+C, then Escape). The address looks like `https://www.wowhead.com/forever/npc=` followed by a number. Zone pages have no Wowhead button.
- [ ] Open a material's page (for example `Lesser Mana Potion` or `Mageroyal`) on a character of one faction. The vendor it names is one your character can use, not one of the other faction. A creature that serves only one faction says `Alliance` or `Horde` at the end of its top line, and on a zone page the other faction's vendors and trainers come last, marked `(Alliance)` or `(Horde)`.
- [ ] Long names in the lines that say where to get something are cut off at the edge of the window on a single line. They never wrap onto a second line. No error box on any of these pages.

## Recipes and the Crafting page

Use a character with a crafting profession.

- [ ] Click `Crafting`. The page lists "what you can make right now" from what is in your bags. Compare it with the game's own profession window: the same recipes should be craftable. The profession buttons across the page (`All`, then your own professions, then the rest) filter the list, and the filter box narrows it by name.
- [ ] With the Compendium window open on a recipe page, loot or buy one of its materials. The count on the page changes within a second, without closing and reopening the window. The same goes for the `Crafting` page's "what you can make right now" list.
- [ ] Open a recipe you do not know that a trainer teaches. Under `HOW YOU LEARN IT` it says `Trainer, skill <n>`, then the cost, then `nearest:` with a trainer's name and zone you can click, and a `Show on map` button for that trainer. A recipe taught by a pattern or recipe item names that item as a link (for example `Pattern: ... sold by a vendor, skill 110`).
- [ ] Open three recipes you know well. Compare the materials and the counts on the page with the game's own profession window. Then click the `Wowhead` button on each recipe and compare the four skill numbers (the orange, yellow, green and grey levels) with what Wowhead shows. Tell us about any mismatch, with the recipe name.

## Profession pages

- [ ] Click `Professions`. Your professions are listed with your skill and the maximum, for example `75 / 150`. Click one of your crafting professions. The skill and maximum match the game.
- [ ] The first step on the page names a recipe you can actually make right now, and that recipe is orange or yellow in the game's own profession window.
- [ ] On a profession page and on the panel beside the profession window, every recipe it tells you to make is one you know, or it says to learn it first and where (`Learn it first: Trainer, skill <n> · costs ... · nearest: <trainer>, <zone>`). It never tells you to make a recipe that only drops or is sold by a vendor unless you already know it. The panel shows no `Craft` button for a recipe you have not learned.
- [ ] `Full path` scrolls on until skill 300, or ends at a plain line telling you to visit a trainer. `Trainers` lists a trainer you recognise.
- [ ] On a character with a gathering profession (Mining, Herbalism, Skinning), the page lists the nodes or creatures with the zones they are found in. A herb whose node and item share a name (for example `Peacebloom`) opens the item page when clicked. On the Skinning page, a new skinner (skill 1) is told `Skin beasts up to level 10`.
- [ ] Open the Fishing page. It says `Fishing areas are not covered yet.` and does not carry a label saying "from Classic, not rechecked".
- [ ] Every profession your character has is in the `Professions` list. (First Aid and Cooking are asked about in the last section.)

## The "You are here" strip and the suggestions

The strip is the single line along the bottom of the window, to the right of the menu.

- [ ] The strip shows your zone, your level and your professions. Walk into another subzone: the zone part of the strip changes within a second.
- [ ] Open a profession window in the game (for example Tailoring or First Aid). Within a second the first suggestion becomes that profession, and the strip and the `Suggested` page both show it.
- [ ] Pin a recipe you do not have the materials for (open the recipe's page in the Compendium and press its `Pin` button). The strip gains an entry starting `Need:` with the missing count and material. It opens the recipe when clicked.
- [ ] Click your zone on the strip. The zone page opens. Click one of your professions on the strip. Its page opens.
- [ ] Optional: if the strip's text ever runs out of room (for example in a place with a long name), it is cut off on one line and never wrapped onto a second line.
- [ ] The `Suggested` page shows the same suggestions as the strip, as large cards above Favourites and Recent.

## Map pins

- [ ] `Show on map` works from each of these places: a creature page, a trainer on a profession page (under `Trainers`), a vendor shown for a material on a recipe page, and a zone page (this pins the middle of the zone; the button does not sit on top of the page's heading text). Each opens the map on the right zone with a pin, and if you have TomTom its arrow points at the pin.
- [ ] While in combat, press `Show on map`. The pin is still set and chat says `Open your map to see the pin for <name>.`
- [ ] With TomTom on, type `/reload` after placing a pin. The waypoint is gone, and TomTom did not print a chat line when the pin was placed.
- [ ] Optional: with TomTom off, if you ever press `Show on map` and no pin appears, the map should still open and chat should say `Could not place a map pin for <name>.` (with the name of the place). Do not go looking for such a map.
- [ ] Use `Show on map` a few times, then fight something and open and use the map. No message about a "blocked action" or "interface action failed" names Forever Compendium.
- [ ] Turn off both TomTom and Auctionator and type `/reload`. Everything still works: you get a map pin and no prices.

## The panel beside the profession window

- [ ] Open a profession window. A panel appears beside it. It names a recipe that is orange or yellow in the game's own list. The count, and the "you can make" number, are right for what is in your bags.
- [ ] Click the `?` button on the panel. Each material is shown with where to get it and a price.
- [ ] Click `Craft`. It makes that many and stops. The game shows no message about a "blocked action" or "interface action failed" naming Forever Compendium. Clicking `Craft` while in combat: tell us what the game does.
- [ ] For a yellow recipe the panel may make fewer than the `Make` total, so no material is wasted past the point where the recipe stops being the best one. The small line then ends `crafts <n> at a time so none are wasted`. Check the batch finishes, the panel updates, and pressing `Craft` again carries on with the rest.
- [ ] When the recipe stops being the best one, the panel moves to the next.
- [ ] Buy a material from a vendor while the profession window is open. The `have/need` numbers and the `you can make` number change within a second.
- [ ] Enchanting: the panel shows `cast it from the profession window` and no `Craft` button.
- [ ] Open Mining's smelting window. While a smelting recipe is orange or yellow, the panel names it and has a `Craft` button. Otherwise it says `Nothing to craft for skill here: gather instead.` with no `Craft` button, and never tells you to visit a trainer for recipes. The link at the bottom reads `Where to gather` and opens the Mining page. The profession name at the top of the panel opens its page. Another game window opened on top of the panel covers it, like any other window.
- [ ] Switch to another profession while the window stays open (for example open Cooking from the spellbook). Within a second the panel's title and recipe change to the new profession. Press `Craft` straight after switching: it must not craft a recipe from the previous profession (it redraws instead). Press `Craft` straight after a skill-up: the batch is the right size for the new skill.
- [ ] Drag the panel somewhere else. It stays there after you close and reopen the profession window and after `/reload`, and is never off the screen. Type `/fc helper reset`: chat says `Profession helper position reset.` and the panel goes back beside the profession window.
- [ ] Click the `x` on the panel. It hides until the profession window is opened again.
- [ ] Links on the panel (recipe names, materials, creatures, zones, `Full path`) open the Compendium window on that page. Holding the mouse over a material shows its card.
- [ ] Close the profession window. The panel disappears.
- [ ] Type `/fc helper`. Chat says `Profession helper is off.` and the panel stops appearing. Type `/fc helper` again. Chat says `Profession helper is on.` and the panel returns when you open a profession window.

## Advice and filters (added after the first in-game session, 2026-11-29)

- [ ] Open your profession's page. The next steps read like a levelling guide: one recipe for a stretch of skill, then the next, never back to an earlier one. Under the skill line it says `Cheapest and easiest, by auction and vendor prices` (with Auctionator) or `by vendor prices and estimated values` (without).
- [ ] The path starts with the material your profession makes for itself where there is one (bolts of cloth for a tailor), and does not ask for things another profession has to make for you, or for rare drops, when a plainer recipe is available. Tell me any step that looks wrong, with your skill at the time.
- [ ] Click `Crafting`. It opens on your own profession, on `Gives skill`: only recipes you can make from your bags right now that still give a skill point. `Can make now`, `Recipes I know` and `All recipes` widen the list. `All professions` lists every recipe in the game.
- [ ] Each row shows how many you can make (`3x`), what one craft sells for (`auction` when Auctionator has a price, else `vendor`), and `Disenchants` when the product can be disenchanted. Compare two or three sell values with the game.
- [ ] Open a material you carry, such as a cloth. `USED IN, AT YOUR SKILL` lists the recipes you know (with their colour) or can learn now; the `All uses` button adds the rest, each saying `needs <profession> <skill>` or `not your profession`.
- [ ] Open a city's zone page. People are grouped as `TRAINERS`, `VENDORS` and `CREATURES` with a count, and each line says what the person is for (`Sells Coarse Thread, Fine Thread, +3 more`). Those useful to your professions come first and end with `(for <profession>)`. The `Trainers`, `Vendors` and `Creatures` buttons narrow the page.
- [ ] The path fits your character's level (added 2026-11-29, after "for 140 it's telling me to make magecloth"). A level 28 tailor at 137 is told to make Formal White Shirts from silk, not Bolts of Mageweave. Materials that only creatures well above your level drop come later, or not at all, unless Auctionator has a price for them.
- [ ] No step asks for a material the Compendium cannot say where to get (an alchemist is not sent fishing), unless Auctionator has a price for it.
- [ ] The only time the path comes back to a recipe is after a short run of your profession's own material (silk bolts at 100, between two runs of woollen shoulders). Tell the builder if that reads badly.

## The dungeon guide (added 2026-11-29)

Use a classic dungeon such as Deadmines or Ragefire Chasm.

- [ ] Walk in. A panel appears with the dungeon's name, `0 / N bosses`, the first boss, and a map of the floor with the route and numbered boss markers.
- [ ] **The important one:** is there a round marker on that map where you are standing, and does it move as you walk? If there is no marker, read the small line at the bottom of the map and tell me what it says.
- [ ] Is the map picture the right one for the dungeon, and does the route line follow the corridors you can walk?
- [ ] Kill the first boss. Its marker turns green, the count goes up, and the panel moves to the next boss with `Go:` and, for some bosses, `Tip:`.
- [ ] `Done, next step` ticks a boss by hand; `Back` undoes it.
- [ ] In a dungeon with named rooms (Deadmines: the Mast Room), the panel says `You are in: Mast Room` when you enter it.
- [ ] Walk onto the next floor of a dungeon. After the boss before it is ticked, the map changes to that floor.
- [ ] With a group: do the other players show as smaller markers?
- [ ] The `x` hides the panel until you next enter a dungeon. `/fc dungeon` turns it off and on.
- [ ] Click `Dungeons` in the Compendium's menu, then a dungeon. It lists every boss in order and shows the map; `Show on map` marks the entrance on the world map.
- [ ] In one of the new Forever dungeons the panel shows the steps but no map picture and no marker. That is expected for now.

## Travel routes (added 2026-11-29)

- [ ] Open the page of a zone far from you. Above everything else it lists `HOW TO GET THERE` as numbered steps: go to a flight master, fly, then a last stretch on foot. Does the flight it names exist, and is it the one you would take?
- [ ] `Show on map` on the first step pins the flight master's town.
- [ ] Open the page of a zone on the other continent. The steps include a boat or zeppelin by its route name, such as `Take the boat (Stormwind - Auberdine).`, with a step before it that pins the dock. Is the dock where the pin says?
- [ ] The addon decides which faction may use each boat and zeppelin (zeppelins Horde, harbour boats Alliance, goblin boats anyone). Tell me if it ever sends you to one you cannot use, or avoids one you can.
- [ ] Open a flight master's map once, then look at a route again. It should now use only flight points you have. (Before that it says it is assuming you know them all.)
- [ ] A creature's page and a dungeon's page show the same kind of steps, to the creature and to the dungeon entrance.
- [ ] Walking steps are straight lines. Tell me any that send you through a mountain badly enough to be useless.

## Bank, alts and Wowhead (added 2026-11-29)

- [ ] `Crafting`, `Gives skill`: recipes you can make from your bags come first (`3x`), then ones you could make with what is in your bank or on other characters (`+2 stored`), then ones you have no materials for (`need materials`). Check one `stored` number against your bank and an alt.
- [ ] Alt counts need the Syndicator addon (it comes with Baganator) and each alt to have been logged in once since it was installed. Without it, only this character's bags and bank are counted.
- [ ] Right-click any name anywhere in the Compendium: an item, a creature, a recipe, a profession, a zone. A small box appears with its Wowhead address selected. Press Ctrl+C, paste it into your browser. Does the page that opens match?
- [ ] Zones and dungeons open a Wowhead search for their name instead of the page itself. Is the right page the first result?
- [ ] The `Wowhead` button at the bottom right appears on every page about one thing.

## The look

The window should match `design\mockups\chosen-look.html` (open it in a browser to compare).

- [ ] The window, the panel beside the profession window, and the hover card are solid black. The game does not show through, and no part of the black is lighter than the rest.
- [ ] Each of those three has a thin metal rim with rounded corners. The corners are smooth, not jagged, blurry, or stretched.
- [ ] Pages are made of rounded cards with thin pale outlines. On a recipe page, `YOU NEED` and `HOW YOU LEARN IT` are separate cards with a small gap between them, and each card's sides line up from its heading to its last row.
- [ ] Each material starts with a rounded tag such as `0/2` or `14/6`: red when you are short, green when you have enough. A material you are short of also has a thin red edge on the left of its row.
- [ ] The recipe page's top card has a tag in words (`2 materials short`, or `You have every material`) and a coloured skill bar with a white mark at your skill.
- [ ] `Pin` on a recipe page and `Craft` on the panel are the game's own red buttons with gold text. Every other button is dark with a pale outline, and gets brighter under the mouse.
- [ ] The menu on the left has no boxes around its entries; the page you are on has a soft highlight in the theme's colour (blue in Black Glass).
- [ ] Text is a narrow, plain font (not the game's usual serif lettering) and is easy to read at arm's length.

## Themes, Settings and small conveniences (added 2026-11-29)

After installing this version, close the game fully and start it again once (a new file was added).

- [ ] `Settings` is the last entry in the menu on the left. `/fc settings` opens it too.
- [ ] Under `THEME`, click each of `Black Glass`, `Warcraft Dark`, `Slate`, `Arcane`, `High Contrast`. The whole window changes colour at once, with nothing left in the old colours: the menu, cards, buttons, tags, text. The button of the theme in use is outlined.
- [ ] With a theme other than Black Glass on, open the other pages, the panel beside the profession window, an item's hover card and (in a dungeon) the dungeon guide. They are all in the new theme. Tell the builder about anything that stayed blue or black.
- [ ] Every theme is easy to read. Red and green count tags and the orange, yellow, green and grey skill colours look the same in every theme.
- [ ] Log out and back in. The theme you chose is still on.
- [ ] Under `SIZE`, click `125%` and `90%`. The window grows and shrinks with its top left corner staying put, and the hover card follows. `100%` puts it back.
- [ ] Under `OPTIONS`, each button says `: on` or `: off` and changes with one click: the profession helper, the dungeon guide, the minimap button, and copying Wowhead addresses. Nothing is printed in chat.
- [ ] `Reset window position` puts the window back in the middle of the screen. `Reset helper position` puts the panel back beside the profession window.
- [ ] Open the chat box (press Enter), then hold Shift and click an item's name in the Compendium. The item's link appears in what you are typing. Without the chat box open, a short line under the menu tells you to open it first.
- [ ] `/fc help` lists the commands. `/fc theme slate` changes the theme and says so.

## Things that should never happen

- [ ] Nothing from the addon is on screen after logging in except the minimap button (unless you hid it).
- [ ] No chat line from the addon appears except in reply to something you did: a `/fc` command, or a click on `Show on map` that could not place or show a pin.
- [ ] With `/console scriptErrors 1` on, play normally for an hour (travel, fight, craft, open and close windows). No error box names `ForeverCompendium`.
- [ ] Open the window while in combat. It opens and works.
- [ ] Log in on a brand-new level 1 character with no professions. Open `/fc`. The strip shows the zone and level, the `Suggested` page offers `Browse all recipes`, `Crafting` says `You have no crafting professions yet.`, and no error box appears at any point.

## Things only the game can tell us

Please answer each of these even when everything looks fine.

- [ ] Are the rounded corners and the rim there at all? If the window has square corners and plain grey lines instead, the images did not load: say so. It still works; I need to change the image format.
- [ ] Is the text the narrow plain font, or the game's usual lettering? If it is the game's, the fonts did not load: say so.
- [ ] Change the game's UI scale (Options, Graphics, UI Scale) to its smallest and largest. Do the rim and the card outlines stay clean, or do lines disappear or double up?
- [ ] How long does the game freeze the first time you open the window after logging in? Count roughly. If it is longer than about two seconds, say so.
- [ ] Do the Wowhead addresses open the right pages? Open one recipe address, for example `https://www.wowhead.com/forever/spell=2331` (Minor Mana Potion), one item address, for example `https://www.wowhead.com/forever/item=2589` (Linen Cloth), and one creature address from a creature page's `Wowhead` button. Does each open the page it should?
- [ ] Does the panel appear beside the profession window or on its own somewhere else? Which profession window does the game use (the standard one, or another)? Tell us what you see.
- [ ] Does the `Craft` button work and make the number the panel says?
- [ ] Type `/run print(C_TradeSkillUI.StopRecipeRepeat)` in chat. Does it print `nil`, or does it print the word `function` followed by an address?
- [ ] When text in the strip is too long, does it end with `...` (an ellipsis)?
- [ ] On the `Crafting` page, do all the profession buttons across the top fit on the page, or are some cut off or on top of each other?
- [ ] Type `/run print(IsPlayerSpell, C_SpellBook and C_SpellBook.IsSpellKnown)` in chat and tell us what it prints (two words, each `nil` or `function` followed by an address). Then open `Crafting`: does the "What you can make right now" list match the recipes your character really knows, and do recipe pages you know say `Known`?
- [ ] On a character that has learned them, do First Aid and Cooking appear among the character's professions on the `Professions` page, and do they get a recipe page, a "You are here" entry and a panel when you open their windows?

## For the builder: where each check came from

This table is for the people who built the list, not for the person ticking it. It shows which section of the old collected list each heading drew from, so nothing is lost.

| Heading | Old sections it drew from |
| --- | --- |
| Before you start | Task 1 (scriptErrors setup), new checks (nothing on screen after login) |
| Opening and closing the window | Task 1, Task 10 (look, drag, Escape, key binding, minimap button, AddOns list entry, data addon missing), Task 13 (`/fc minimap`) |
| Searching | Task 10 (search, `/fc linen`, Suggested lists) , Task 13 (Suggested cards) |
| Item, creature and zone pages | Task 19 (all seven checks), Task 10 (Wowhead addresses, creature address part) |
| Recipes and the Crafting page | Task 11 |
| Profession pages | Task 12, Task 13 (Fishing page), Task 10 (First Aid and Cooking carried check) |
| The "You are here" strip and suggestions | Task 13 (strip, clicking, long names, Suggested cards), Task 10 (open profession recognised, carried check) |
| Map pins | Task 13 (all `Show on map` checks, TomTom and Auctionator off) |
| The panel beside the profession window | Task 16 (all nine checks) |
| Things that should never happen | Task 15 brief (new checks) |
| Things only the game can tell us | Task 20 (pause), Task 10 (Wowhead addresses, First Aid and Cooking), Task 16 (which window, Craft, stop function), Task 13 (ellipsis), Task 11 and Task 12 (profession buttons), final fix wave (which call says a recipe is known) |
| Lines added by the final fix wave | Critical 1 (recipes on the path you know or learn first), Important 3 (counts follow the bags), Important 4 (faction), Important 5 (skinning), Important 6 (learn line), small 4 (node item link), small 9 (`/fc helper reset`), small 11 (chat rule) |
