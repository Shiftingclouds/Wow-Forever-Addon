# Forever Compendium

An in-game reference for World of Warcraft: Forever that reads like a wiki. You open it when you are stuck, and it shows what to make, what materials it needs, how many you have, and where to get the rest. Every item, creature, zone, recipe and profession name on a page is a link to its own page.

The Compendium covers crafting, profession levelling, items, creatures, zones, travel routes and dungeon guides. It also has a helper beside the profession window and a guide for the current dungeon. See [Creative direction](CREATIVE_DIRECTION.md) for the design and the next priorities.

## Getting around

The [winged sapphire book](design/mockups/FieldGuide.png) opens the Compendium from the minimap. **Settings → Painted artwork** switches between illustrated and outline icons. High Contrast always uses outlines and preserves your preference for other themes. The open book on Suggested changes from a landscape to a [dungeon gate](design/mockups/DungeonTome.png) inside a recognized dungeon. Both illustrations are decorative. Use the map buttons for directions.

On the [Professions page](design/mockups/Professions.png), select any part of a card to open the profession. Learned skills come first and show progress towards their trained maximum. Counts on other crafting cards include all recipes for that profession in the installed pack.

Open `/fc` and choose **Suggested**. The top card, **Where you left off**, shows the last page you had open and what belongs to it: for a recipe what it makes and takes, for a creature its zone and drops, for a dungeon its zone and bosses. Click any of the names, or **Open it again**. A pinned batch stands right under it. Inside a supported dungeon its map comes first, with **I'm lost**. What is found in the zone you are in stands on top of **Farms & gold**, with **Only this zone** and **Zone guide**. Each profession bar shows your current skill relative to its trained maximum.

Type at least two letters in the search box. Apostrophes, colons and words in between do not matter: `dire maul east` finds Dire Maul: East, and `bolt linen` finds Bolt of Linen Cloth. Choose **Items** or **Recipes** to tell a finished item from the instructions for making it. You can also narrow the results to professions, creatures, zones or dungeons. A new search starts on **All**. Use the **×** to clear a search and return from the results. **Back** returns from a result to your selected category.

## Leveling

`/fc level`, or **Leveling** in the menu: which quests are worth your time, for the character you are on. It goes by your level, side, race, class, professions, the quests you have done and those in your log.

| Tab | What it shows |
| --- | --- |
| Route | Your quest log first, what is ready to hand in on top. Then up to six stops: where to go next, which quests to take there, the XP, about how long, and the level you leave with. Quests that open on the way are counted in. |
| Don't miss | Rewards better than what you wear, bags of 10 slots and more, and the quests of your class, up to 4 levels ahead. |
| Skip | What you could take now and is not worth it, each with the reason: a long way for little XP, slow drops, too low for you. A quest that leads to a good reward is never on it. |
| Dungeon quests | By dungeon, so you have them all before the run. |
| My characters | Each character that logged in with the addon: level, zone, professions, next stop, and about how rested it is by now. The most rested first. |

**Skip it** and **Do it anyway** overrule the page for this character; **Reset skips** forgets that. The button on a row pins what comes next: who gives the quest, where to do it, or where to hand it in. **Guide me** does that by itself: the pin moves on as you take, finish and hand in quests, with TomTom's arrow when you have it. It never opens the map.

The line on top gives the XP to go, your rested XP, XP an hour since you logged in and how long the level still takes at that pace.

The minutes are estimates, worked out from what a quest asks for, drop chances and distances. They are good for telling fast quests from slow ones, and tend to run long. Whether an item is an upgrade comes from the addon Forever Leveling BiS when you have it; without it, from the item level of what you wear and what your class can use.

## Farms & gold

Try `/fc farm linen` for cloth or `/fc farm tirisfal` for local leads. An item page also has **Compare farming spots** when the material has mapped sources.

| View | How to use it |
| --- | --- |
| Farm sites | Choose **Drops**, **Herbs**, **Mining**, **Skinning** or **Fishing** directly. **This zone** limits the results to your current map. **My level & skills** is on by itself and follows your level: it leaves out what is too hard for you or needs a gathering skill you lack. It steps aside when you search for a name or open one material, in **My list** and with **In bags**; click it to do without it, which is remembered. It checks the listed gathering skill and allows a creature up to two levels above you, or a gathering zone starting within that range. Skinning still depends on the beast's level. |
| Farm sites → **Most money now** | One place for each material, the best paid first: today's price times how often it drops. Each row also says how the price stands against the usual one and how many are sold a day in the region. `/fc today` opens it, always for your level and skills. A chance that no loot in Forever has confirmed, and a material that hardly sells, stand behind the rest. |
| Farm sites → **Rising prices** | What is furthest above its usual price right now. Needs TradeSkillMaster. |
| Sell materials | Run an Auctionator scan on your realm, then type `/fc gold`. Compare one suggested site per material by its asking price per unit. Choose **In bags** to sort by the value of the quantity you have. |
| Craft margins | Compare the output of one known craft with the cost of all its materials at auction. **Ready in bags** requires enough for one craft. Open **Recipe** to plan a batch. |
| My list | **Save** follows a material across zones. The list also includes the farmable materials missing from your bags for your pinned batch. |
| My runs | At a spot, click **Start run** for the material you want to track. **Finish** saves the starting location, duration and net change in your bags. Each character keeps the latest 20 completed runs. **Pin start** marks a saved starting point. Finish before reloading the UI or logging out. |

A site row reads **25 from 170 loots (15%)** when Forever's own loots show the chance. **~8% listed** is a chance from older databases that Forever's loots have not confirmed yet. **Only during the Elemental Invasion** marks creatures that are not always there; they come last. **Back** returns to the tab and filters you left.

**Reset** clears all filters in the current view. The **×** in the filter box clears just the search text and any exact item selection.

**Map pin** marks a recorded point with TomTom or a native map pin. For sites with several points, **Pin 1/3** means the next click will mark the first of three spots. The confirmation above the list shows the coordinates you just pinned. The row advances only after a successful pin. Respawns and availability can change.

**Recent loot (4 wk)** shows sources with player reports in the four weeks ending on the displayed ForeverDB date. The counts are items received and loots recorded for the creature or node across zones. A report about a copper vein applies to that node type. It cannot confirm a particular vein was active recently. The wider list also uses historical sources. Locations refresh with the data pack.

**The town checklist** is a small card that comes when you walk into a town where there is something to do: quests to take, recipes and ranks at the trainers, recipes a vendor sells that you do not know, what the bank or a vendor has for your pinned batch, a tool your profession lacks, repairs, full bags. Quests to hand in are on the map already; **Settings → Town** adds them to the card. Click a line to pin the place. The x puts it away until your next visit. Spells of your class are left to What's Training.

**What to do with an item**, in one line on its card and on the game's own tooltips: wear it, keep it, send it to one of your characters, auction it or vendor it. The answer is put together from your profession skills, your pinned batch, your other characters, and the addons you have: TradeSkillMaster and Auctionator (prices), Leveling BiS and Pawn (gear), Syndicator (what your characters hold). An enchanter also hears when dust and essence should bring more than selling (an estimate from the old game's chances), a pattern says which character can learn it, and what you paid at the auction house is remembered. The item's page lists what each of them says. The addons are asked while the game runs, through the functions they offer to other addons; nothing of theirs is copied, changed or switched off. **Settings → Addons** shows which are running, leaves any of them out, and names addons that do the same job as a part of the Compendium.

**Herbs and veins** are on the world map and round the minimap when your character gathers: every place on record that your skill allows, and brighter the ones where you gathered yourself, which are remembered for all your characters. A zone can have more than a thousand, so the map shows more of them the closer you zoom. **Settings → Herbs & veins** chooses which show, where and how large; `/fc nodes` takes them off both maps.

**The Tracker page** has six tabs. **Cooldowns**: transmutes, Mooncloth and the like for all your characters, with a notice when one is ready. **Characters**: their professions and recipes; type a recipe to see who can make it. **Collecting**: `/fc track 20 copper ore`, or **Collect 20** on the page of an item, and a small card counts along, bags and bank together. **Herbs & veins** of the zone you are in, with a pin for the nearest. **Fishing log**: what you caught, by water. **Selling**: what you always or never sell. Log in once on each character to add it.

**Cards beside the game's windows**: at the mailbox what your other characters could use from your bags (a click fills in the letter, you press Send); at the bank the materials there for your pinned batch and your profession guides (a click takes whole stacks); at a trainer the recipes your guide needs now.

**Action bars** wear the look of the addon: diamond buttons (or round, hexagon, octagon, soft square) with a thin moving edge, and a cooldown shade that fits the shape. They are the game's own buttons, only their pictures change, so they work as before, in a fight too. **Settings → Bars** has the shape, the edge, its colour and the switch.

**The mouse** has something that follows it, each kind of its own material: rainbow, aurora, galaxy, comet, stars, sparkles, gold dust, purple, mist, fire, frost, arcane, storm, shadow, hearts, bubbles, blossom or leaves. **Settings → Mouse** has them all, their size, length and brightness, how many small stars, flakes or leaves drift off, a burst on a click, one that picks a kind for you at each login, and off. Further down on the same tab is a light under it: a glow, one ring or two, a star, a rune circle, a flower, a heart or a moon, in ten colours. Arcane has a rune circle of its own round the mouse, with its own switch, size and strength there.

**The experience bar** runs in ten looks: rainbow, nebula, aurora, fire, frost, gold, purple, pink, forest or the colour of your class. **Settings → Experience bar** has them, with brightness, speed, the star at its end, star dust, the rested part in the same colours, and words on it: the percent, what is still to go, or all of it, sized to fit the bar, with a dark outline and a soft shade behind them. The bar itself is the game's own.

**The menu buttons, the bags, the metal round the bars and the minimap** take a colour each: the moving rainbow, one of seven colours, your class, or the game's own. The bags take the shape of your action buttons, and the minimap can be square. The frame of the minimap with the area name and calendar, and the rings of the icons round it, have colours of their own. **Settings → Menu & bags** and **Minimap**.

**The game's red and gold buttons** are dark violet with the thin moving edge and light words, in the game's windows and in those of addons that use the game's buttons. The red cross that closes a window goes with them. **Settings → Buttons** has the colour, strength and ground, and turns all of it off.

**Buff icons, tooltips, the quest list and the bag window** get the thin edge and a dark ground too, each with its own colour, strength and off switch. Buffs take the shape of your action buttons; debuffs keep the game's edge, whose colour says what can take them off. The quest list is Questie's if you have it, and the bag window Baganator's, with stars on its ground. **Settings → Buffs**, **Tooltips**, **Quest list** and **Bag window**.

**Your own frame, your target's**, the target of the target, pet, focus and bosses take the same colours, and their health and mana bars have ten looks each, with shooting stars, star dust or a shimmer on them. **Settings → Health & target**. The gold dragon of an elite and the colour behind a name stay, because they tell you something.

**The chat box** gets a dark ground and the thin edge in place of the game's grey frame, and so do the line you type in and the tabs, which no longer fade to almost nothing. The letters are the storybook ones; the game's own are one click away. What is said, its colours and its size stay as you set them in the game. **Settings → Chat**.

**The cast bar** is a rectangle of violet nebula that a burning comet flies through, with shooting stars that chase it and burst into it, stardust and a rainbow running round it. A channel runs back, and the comet with it. It takes the place of the game's own bar. `/fc cast` shows it over and over, so you can drag it where you want it; right-click it when it is there. **Settings → Cast bar** has its size, colours, what is on it and the switch.

**At a vendor** grey junk is sold by itself, with one line in chat about what it brought. Hold Shift while you open the vendor to skip it. **Vendor: as usual** on the page of an item, or `/fc sell` and `/fc keep`, make it always or never go; a tool, a quest item, what is in an equipment set and epics never go by themselves. A small card offers what else is worth more to a vendor than to anyone: click to sell, right-click to never see it again. The last twelve things sold can be bought back at any vendor. **Repair** by itself is there too, off until you switch it on.

**The fishing bar** comes when you take a fishing pole in hand, or with `/fc fish`. Its one button does what comes next: takes your best pole, puts on your best lure, casts. It can have a key of its own (the game's Options → Keybindings → AddOns). **Weapons back** puts back what the pole took the place of. The game does not allow such a button to change in a fight, so the bar is away until it ends. **Settings → Helpers** can also turn the music down while your line is out, so you hear the splash.

**It learns from your own play**: how long each quest took you, what creatures really dropped, and what an hour in a zone brought. The Leveling route uses your own times in place of the estimates, for all your characters; after five quests the other estimates follow your pace. Farm rows say `You: 6 of 40`, and `My runs` lists your zones once you have farmed one for ten minutes. Loot counts only while you play alone. All of it stays on your PC, in the addon's saved settings.

**Farms of the day** are three or four lines in chat, once a day for each character, a moment after you log in: the best farms you can do now, and what has risen most. Turn them off in **Settings**.

**Prices** come from your own Auctionator scan of today, or else from [TradeSkillMaster](https://tradeskillmaster.com). With TSM's desktop app running you do not need to scan: it fetches your realm's prices about once an hour, and the game reads them when you log in or type `/reload`. The addon only asks TSM through the functions it offers other addons; if the desktop app is not running, those prices are as old as its last download. An Auctionator scan or shopping search can refresh the list while it is open. **Refresh** rereads the local data. **Check AH** starts an exact search at the open auction house. For crafts, it searches the output and all materials. Auctionator prices qualify when they are at most two calendar days old. Craft margins count owned supplies at replacement cost and exclude missing quotes, bound products and nonpositive margins. Asking prices can differ from actual sale prices. The estimates exclude fees and deposits.

After a minute, a positive bag change gives an hourly rate. The gold estimate uses a fresh asking price for that one material. Moving items to or from a bank, trading and crafting also affect your bag count. Compare runs with similar lengths and avoid transfers while timing.

## Find your way back in a dungeon

Choose **I'm lost** on the small dungeon guide, or type `/fc lost` to bring a dismissed guide back during a run. The guide shows the last kill WoW confirmed and the last room it recognized. A name becomes **Last room** after 90 seconds or when the game stops reporting a recognized room. Manually pressing **Done, next step** advances your checklist without inventing a confirmed kill.

1. Use the arrows or click a numbered marker to find a place you recognize. The highlighted number identifies the landmark. Only the game draws a live position marker.
2. Choose **I'm here**. This sets a route starting point. Your boss checklist and current goal stay intact.
3. In Ruins of Lordaeron, Shadowfang Keep and Deadmines, the bright section of a recorded route leads toward the goal when the landmarks can be matched to that route. **Next map** steps through intermediate floors. A recognized floor name can advance the map automatically when it occurs only once along the route.
4. Click a boss marker to make that boss the next step. Letters on the map belong to the tips below it. **Start over** forgets the progress of the current dungeon; a new visit after a reset starts over by itself.
5. Choose **Resume** to return to the ordinary guide. In other dungeons, compare the landmark and goal maps using the route information available. Some floors have only a name and a map.

In Shadowfang Keep, try this after Odo. The route to Fenrus passes through the Vacant Den even though there is no boss to tick off there. In Ruins of Lordaeron, the fireplace in the burned-out house and the red-eyed statue are separate landmarks. Read their notes before approaching or interacting.

## Plan a batch

Open a recipe, use **−** and **+** to set how many times you want to craft it, then choose **Pin** and **View plan**. Shift-click changes the count by five. The ingredient totals, output and estimated cost cover the whole batch.

The plan stays on **Suggested**, right under the page you had open last. Its bar counts how many material types you have enough of in your bags. It checks your bank and, when Syndicator has inventory data, other characters before suggesting a supplier. **How to make** opens a component recipe at the quantity needed. **Show on map** marks a recorded vendor. Click the pinned recipe title to return to the full list.

The pin tracks supplies for a fixed batch. It stays in place until you unpin it or choose a different recipe. Spending materials changes the counts. Making items does not reduce the batch size automatically. Each character has its own pin, farm runs and learned flight points; a pin from an older version goes to the first character that logs in.

The helper starts as a tiny square with the profession's picture, on the upper right corner of the profession window. Click it to open the helper, and click **−** to fold it back into the square. In the matching profession it opens on **Pinned recipe**. Switch to **Raise my skill** to see the levelling recommendation without losing the batch. **View plan** opens Suggested. The main button names a missing material. **Find** puts the seller on the map, or opens the material's farm sites or its page. For a material made with a recipe it says **How to make** and opens that recipe. When your bank or another character holds everything that is missing, the card says so ("Take 12 Wool Cloth from your bank.") and has no such button. Every ingredient for the selected goal is listed with where to get it.

**Craft** appears only when you know the recipe, have the full batch in your bags and the game supports crafting it from the helper. A click rechecks the profession, recipe, count and bags. The number on the button is the number of crafts. A craft that yields three items produces twelve when you click **Craft 4**. Apply enchantments from the profession window.

## For players

Open it with any of these:

- type `/fc`
- click the minimap button
- press the key you give it under Options, Keybindings, AddOns, `Open or close the Compendium`

The `/fc` commands:

| Command | What it does |
| --- | --- |
| `/fc` | Opens or closes the window. |
| `/fc <words>` | Opens the search results for those words, for example `/fc linen`. You can also Shift-click an item in your bags after typing `/fc `. |
| `/fc farm [words]` | Finds recorded farming locations by material, source or zone. |
| `/fc level` | The best quests for you, and which to skip. |
| `/fc today` | The best farms for you at today's prices. |
| `/fc gold` | Opens the material market and craft margin views. |
| `/fc minimap` | Hides or shows the minimap button. |
| `/fc helper` | Turns the profession helper panel off or on. |
| `/fc helper reset` | Puts the helper panel back beside the profession window after you dragged it away. |
| `/fc dungeon` | Turns the dungeon guide off or on. |
| `/fc lost` | Opens the landmark guide inside a supported dungeon. |
| `/fc tracker` | Cooldowns, characters, what you collect, herbs and veins, the fishing log. |
| `/fc track 20 copper ore` | Counts what you collect. |
| `/fc nodes` | Takes the herbs and veins off both maps, or puts them back. |
| `/fc sell <item>`, `/fc keep <item>` | Always, or never, sells it at a vendor; the same again takes it off the list. Without an item: your lists. |
| `/fc cast` | Shows the cast bar to be moved; again, or a right-click on it, when it is in place. |
| `/fc fish` | Shows or hides the fishing bar. |
| `/fc copy` | Makes a right-click on a name copy its Wowhead address at once, instead of showing it in a box. |
| `/fc town` | The town checklist for the town you are in, also after you closed it. |
| `/fc settings` | Opens the Settings page: size, looks, text, and every feature on or off. |
| `/fc theme <name>` | Changes the theme: `night`, `glass`, `warcraft`, `slate`, `arcane` or `contrast`. |
| `/fc lag` | The last freezes of the game, with the addons that took the time. |
| `/fc help` or `/fc ?` | Lists these commands in chat. |

**The window takes any shape** you drag its corner to, from 480 by 360 up to the whole screen. Rows of buttons go on in the next row, texts wrap, cards and columns stack, and what is too long scrolls with the wheel. Narrower than 800, the menu folds to its pictures; point at one for its name. **Settings → Menu → Only pictures** keeps it folded always or never. In a low window the farm filters are behind **Filters**.

`Settings`, at the bottom of the menu, has all of this as buttons, on twenty-four tabs. Sizes, brightness and the like have a slider beside the buttons; the mouse wheel moves it one step. Everything takes effect the moment you click it.

- **Look**: theme; a size each for the window, the pop-ups and helper, the dungeon guide and the town checklist; how see-through the background is; how bright and fast the rainbow edges are.
- **Text**: size, four kinds of letters, brighter small text, with a sample.
- **Features**: every feature on or off.
- **Items**: item cards, the advice, the game's tooltip, Wowhead links.
- **Addons**: which of your other addons the Compendium asks.
- **Town**: what the town checklist names, and from when.
- **Herbs & veins**: which show, on which map, how large.
- **Bars**: the look of the action bars. Off, the game's own buttons are back at once.
- **Experience bar**: its colours, speed, star, dust, rested part and words.
- **Selling**: what happens at a vendor.
- **Menu & bags**, **Bag window**, **Buffs**, **Buttons**, **Tooltips**, **Quest list**, **Minimap**, **Chat**: the colours of the game's own frames.
- **Mouse**: what follows the mouse, and the light under it.
- **Cast bar**: size, colours, shooting stars, what is on it.
- **Helpers**: fishing, cooldowns, the cards at the mailbox, the bank and the trainer, collecting, tracking.
- **Menu**: which pages are in the menu, and the page the window opens on.
- **Behaviour**: Escape, locking everything in place, out of the way in a fight, the map in front, and the resets.

Shift-click an item's name to put its link in the chat box you are typing in. This also works in search results, Recent and Favourites. Right-click any name for its Wowhead address.

Three things appear by themselves: the minimap button, the helper when you open a profession window, and the dungeon guide inside a dungeon. The town checklist, the fishing bar, the cards at the mailbox, the bank, the trainer and the vendor, and a notice at the top of the screen come when there is something to say. Each can be turned off. The window opens only when you ask for it. Chat lines come only in reply to something you did: a `/fc` command, a click on `Show on map` that could not place or show a pin, **Finish** on a farm run, **Check AH** when it cannot search, **I'm lost** where the guide cannot help, or a Shift-click or address copy made on the profession helper while the window is closed. There are six exceptions: what was sold for you at a vendor, a report of an error in the addon itself, one line the first time a new version runs, the farms of the day, a word when a quest giver offers a quest to skip or one not to miss (**Quest hints** in Settings), and the next step while **Guide me** is on.

To check that everything works in the game, follow the list in [docs/checklists/project-1-acceptance.md](docs/checklists/project-1-acceptance.md).

### Keep it up to date

A WoW addon cannot go online or change its own files, so a small helper in the `updater` folder does it from outside the game. It needs Windows and nothing else.

1. On this project's GitHub page, choose **Code → Download ZIP**, and unpack it.
2. In the `updater` folder, double-click one of these:

| File | What it does |
| --- | --- |
| `Update Now.cmd` | Looks once and installs the newest version. It also installs the addon for the first time. |
| `Turn On Auto Update.cmd` | Does the same, and from then on updates by itself while you play. You need to do this only once; you can delete the unpacked folder after it. |
| `Turn Off Auto Update.cmd` | Stops that. The addon stays installed. |

Auto update works only while the game runs: it looks a few minutes after you start the game, and then once an hour. When a new version is in, a small message on top of the game tells you to type `/reload`; after that, a line in chat names the new version. The message goes away with a click or after a minute, and never takes the keyboard from the game.

`/reload` does not find new files or pictures. A version that has those waits until you close the game, and the message says so.

A download that is not complete, or that holds anything but addon files, is refused, and the version you have stays. If you installed a higher version than the one on GitHub, it is left alone. It sends nothing about you, and it does not update itself.

What it did is written to `%LOCALAPPDATA%\ForeverCompendium\update.log`. The version you have is at the foot of the **Settings** page. If your game is in an unusual place, run `updater.ps1` with `-AddOns "<your AddOns folder>"`.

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

The game tables GroupFinderActivity and Map must be in the download cache for the dungeons' suggested levels and entrances. In a second copy of this project, set `PYTHONPATH` to that copy's `tools` folder first; the build refuses to write into another copy.

Facts that no source has are entered by hand, each with its origin: `content/corrections.json` (currencies, sellers and levels from Blizzard's hotfix notes, what is fished, who belongs to a faction that starts hostile, and which raids are not open yet: delete a raid's entry and rebuild once it opens), `content/trainers.json` (trainers missing from both lists, from Warcraft Tavern's trainer pages) and `content/zone_levels.json` (the levels of the zones Forever added). `tools/fc_tools/zones.py` decides which zone a point is in; `nodes.py` works out what each herb and vein gives and where it grows.

To update the locations and loot samples, run the following command from the development checkout with its cached game tables. It retrieves the numbered ForeverDB chunks and licences, verifies the Git blob IDs and rebuilds the data pack. Deploy both folders after testing. The pack now uses the [ForeverDB](https://github.com/foreverfraddons/forever-db) version of 2026-12-22; `content/sources.json` records the version of every source. Game tables have a separate build number.

```
.venv\Scripts\python.exe -m fc_tools.build --refresh-foreverdb
```

The farm data can refresh itself on the PC this project is on. Double-click one of these in `tools`:

| File | What it does |
| --- | --- |
| `Farm Data Every Week.cmd` | Fetches fresh farm spots and drops from ForeverDB once a week. |
| `Farm Data Every Day.cmd` | The same, once a day. The last one you clicked counts. |
| `Farm Data Off.cmd` | Stops that. |
| `Farm Data Now.cmd` | Does it once, now. |

`fc_tools/refresh.py` builds in a copy of the last commit (`build/refresh`) and checks the result: every table keeps at least nine tenths of its rows, and every farm site has a zone, places, a source and a possible chance. Only then does the new data take the place of the old in the game and in the project, where it waits to be committed. Data somebody is working on is never overwritten. When the game runs, a message on top of it says to type `/reload`. A run that fails changes nothing and is tried again the next day; after two weeks of failing there is a message. What it did is in `%LOCALAPPDATA%\ForeverCompendium\farm-data.log`. It uploads nothing.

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

Copy both addon folders into the game. Close the game first, or restart it fully afterwards: `/reload` does not load new pictures and fonts. The new version takes the place of the old one only after it has been copied completely, so a run that fails leaves the old one working. The default target is `C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns`; to use another AddOns folder, set `FC_ADDONS_DIR` first (PowerShell: `$env:FC_ADDONS_DIR = "D:\path\AddOns"`):

```
.venv\Scripts\python.exe -m fc_tools.deploy
```

Before every upload to GitHub, raise the version number and check it. The updater goes by this number alone: with the old number, no PC fetches the new version:

```
.venv\Scripts\python.exe -m fc_tools.release 0.3.0
.venv\Scripts\python.exe -m fc_tools.release
```

The addon is two folders: `ForeverCompendium` (the code) and `ForeverCompendium_Data` (the generated data, loaded on demand). The design is in `docs/superpowers/specs/`.

### How the levelling path is chosen

`Core/Path.lua` plans the whole path at once: the cheapest way from the character's skill to the end, where changing recipe costs something, so it stays with one recipe over a stretch of skill. It returns to one it left only after a short run of a material the profession makes for itself (bolts). What a material is worth comes from `Prices.Estimate`: the cheapest of a vendor's price, its auction price (with Auctionator) and what its own materials are worth. Something skinned or gathered without a known auction price is also compared at four times what a vendor pays for it, and so is anything with no price at all. Vendor prices count only sellers who are always there and take gold. A material the profession makes for itself (bolts) is free while each craft is certain to give a point. Each extra kind of material adds a quarter, and a recipe needing another crafting profession's product with no auction price is a last resort. The path stays with the recipe the player is on unless another is clearly cheaper. It leaves out recipes with a cooldown of an hour or more, recipes only a specialist is taught, recipes of the other side and recipes that give no skill. Where no trainer recipe gives skill, it ends with the best recipe to get from a vendor, a quest or a drop.

### The look

There are six themes: Night Sky (the one a player gets), Black Glass (the base the others are written against), Warcraft Dark, Slate, Arcane and High Contrast. Everyone who already had the addon is moved to Night Sky once; a theme chosen after that stays. A theme is a list of the colours it changes, in `UI/Theme.lua` and `design/tokens.json` (a test checks they match and that each theme is readable). Colours are only ever set through `Widgets.TextColor`, `Widgets.VertexColor`, `Widgets.LineColor` and `Widgets.Gradient`, by name: that is what lets a theme change repaint everything already on screen. A test fails if a colour is set any other way.

The look is Night Sky, chosen on 2026-12-21: `design/mockups/suggested/index.html` shows the target in a browser, and `DESIGN_MEMORY.md` has the rules. The red and green count tags come from the older "black glass" look. Colours, sizes and image names live in `design/tokens.json`, mirrored by `ForeverCompendium/UI/Theme.lua`; change both together.

**Night Sky** adds star fields behind cards, edges that run through the rainbow, and icons a rainbow rolls over when you point at them. Its pieces are in `UI/Night.lua`: `Widgets.Sky`, `Trim`, `GlowIcon`, `MainButton`, `NeedTag` and `Star`. One clock (`Widgets.Clock`) moves them all, at most 30 times a second, and stops when nothing on screen is moving. In the other themes the same pieces are plain, and **Settings → Moving colours** makes every colour stand still. The profession helper, the hover card and the address box are built from these pieces. So are the main window, the Suggested page (`UI/Pages/Home.lua`) with its dungeon map, and the summary cards of the other pages.

The small images for rounded corners and the rim are drawn by a script into `ForeverCompendium/Art`. After changing a radius or the rim colours, draw them again:

```
.venv\Scripts\python.exe -m fc_tools.art
.venv\Scripts\python.exe -m fc_tools.symbols
```

The Night Sky pictures (the two skies, the rainbow, stars, corners and glows) are drawn into `ForeverCompendium/Art/Night`. Draw them again after changing the edge's rainbow in `design/tokens.json` or a painted picture:

```
.venv\Scripts\python.exe -m fc_tools.night
```

The title in the title bar is a mask of the letters and one of the line round them, in `ForeverCompendium/Art/Title`; `UI/TitleArt.lua` moves the nebula and the falling stars behind them. `python tools/title_picture.py` draws it again; that one needs a Python with Pillow.

## Where the data comes from

Wowhead is linked to from pages, never copied.

- **The game's own tables**, read through [wago.tools](https://wago.tools/db2): Blizzard Entertainment game data for recipes, skill levels, materials, products and item names, where a recipe is made and its cooldown, the levels the Group Finder suggests for dungeons, and the place of the zones Forever added.
- **ForeverDB** ([forever-db](https://github.com/foreverfraddons/forever-db)), GPL-3.0: vendors, drops, skinning, gathering nodes, creature and zone places and outlines, trainers, maps, quests and their rewards, containers, events and disenchanting. A drop chance is followed by the loots counted in Forever; below 20 loots only the count is shown. It merges several open databases; their licences are listed in `ForeverCompendium_Data/LICENSE-DATA.txt`, with the licence texts shipped alongside it.
- **What's Training** and its companion addon **What's Training: Recipe Sources** (MIT licence): which skill is needed to learn a recipe, how it is learned, who teaches it, and what else it asks for (specialisation, reputation, Merchant's Favor, side). The version copied is in `vendor/whats-training/VERSION`; write the new number there when newer files are copied. The licence is in `ForeverCompendium_Data/LICENSE-WhatsTraining.txt`.

Every data file is stamped with the game build it was checked against (shown at the foot of Settings). The full record of sources is `content/sources.json`.

## Credits and licence

- The minimap button is adapted from Forever Dungeon Routes by Checkov23 (MIT licence). Its licence is in `ForeverCompendium/LICENSES/ForeverDungeonRoutes-MIT.txt`.
- The dungeon routes, boss stops and notes, room names, floors and entrances come from Forever Dungeon Routes 1.7.3 by Checkov23 (GPL-3.0-or-later). Some entrances come from OpenMap (MIT licence). Its data files are kept unchanged in `vendor/forever-dungeon-routes`, and the data addon ships its licence as `LICENSE-ForeverDungeonRoutes.txt`. Its hand-drawn maps of the new Forever dungeons are not used; they belong to their artist.
- Flight points and which connect come from the game's own tables (TaxiNodes, TaxiPath) by way of wago.tools. The boats and zeppelins of WoW: Forever, with their docks, come from OpenMap's places table (MIT licence), which its authors generate from the game's tables; the file is kept unchanged in `vendor/openmap`, and the data addon ships the licence as `LICENSE-OpenMap.txt`. Which faction a transport serves is our own judgement (`side_of` in `tools/fc_tools/travel.py`).
- Showing the player's position on a dungeon map uses the game's own position layer (`UnitPositionFrame`), a technique seen in OpenMap (MIT licence). No code was copied.
- The fonts are Almendra by Ana Sanfelippo (`ForeverCompendium/Fonts/Almendra-OFL.txt`) and Philosopher by The Philosopher Project Authors (`ForeverCompendium/Fonts/Philosopher-OFL.txt`), used unchanged under the SIL Open Font Licence 1.1.
- Forever Compendium itself is licensed under GPL-3.0 (see `LICENSE`; the addon folder ships the same text as `ForeverCompendium/LICENSE.txt`).
