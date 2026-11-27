# Forever Compendium: design draft

Date: 2026-11-26
Status: owner edited the draft and said to go ahead, 2026-11-26. Claude then
worked the owner's edits through the rest of the document; those follow-on
changes are listed under "Changes after the owner's edits" and are still the
owner's to overrule. One point is open: copying Wowhead's data (see Constraints).
Working name: Forever Compendium (addon folder `ForeverCompendium`, slash command `/fc`)

## What this is

An in-game reference book for World of Warcraft: Forever. You open it when you are
stuck and it shows you the answer on one plainly laid out page: where to go, what
to do, what to bring. It covers four subjects: dungeons, crafting, professions,
and quests.

It is a book, not an assistant. It never talks to you. Its one piece of awareness is a row of suggested pages
based on where your character is and what they are doing. As well as showing where you are: What dungeon, what boss. What level or profession, what mat you need and where to get it. What quest and a link or copy of the WowHead page's info for it. 
(The "where you are" part is the "You are here" strip described under "What you see".)

## Why

The owner's words: "I'm confused, where do I go, what do I do, how do I do it."
Today the answer means alt-tabbing to a website and digging through a busy page.
The compendium puts the answer inside the game, one click away, already turned to
the right page.

Specific things the owner asked for:

- In a dungeon: see where I am, where the bosses are, and how to get to them.
- For crafting: know what to get in order to craft something, where to get it, and what level you'll need and more.
- Information laid out really plainly with nice user friendly interface.
- A good-looking interface.
- Information that can be trusted.

## Goals

1. Any page answers its question without scrolling past filler. The first screen
   of a page holds the answer.
2. The suggested row usually shows the page you were about to look for.
3. Every fact on a page shows where it came from and which game build it was
   checked against, with a Wowhead link for a second opinion.
4. The addon stays out of the way: nothing on screen until you open it, and no
   measurable slowdown while it is closed. Except for letting you know when someone has requested something you can make in trade or general chat with a quick button to reply with a premade message. Also include links on how trade works between people, for instance the proper etiquette for enchanting trade. 
5. Track important information needed to make things work, including in game information and out of game website information. 
   (Claude's reading: in game, the addon keeps track of your character: place,
   level, professions, bags, quests, bosses killed. Out of game, the project
   keeps a record of which website or data table each fact came from and when
   it was last checked, and the build tools refresh it.)

## Non-goals

- A step-by-step levelling route (RestedXP and similar already do this).
- Auction house prices or gold-making advice. Can utilize the info Auctionhouse add-on provides though.
- Raid strategy. Dungeons only in this design; raids can follow later.
- Languages other than English in the first version.
- Replacing Questie's map icons. The quest section is a reference, not a tracker.

## Anti-goals

These would make it a failure even if everything works:

- Wrong information presented as fact. An unverified page must say it is unverified.
- Nagging: pop-ups, chat messages, sounds, or anything that opens by itself.
  The craft request alert (Goal 4) is the single allowed exception, and it is a
  small button, not a pop-up.
- Pages that read like a wiki dump. If a page needs scrolling to find the answer,
  the page is wrong. Some scrolling is fine, just highlight important sections.
- An interface that looks like a default grey addon window.

## Constraints found during research

**The game.** WoW Forever launched 2026-11-04. Level cap 60, Classic-style rules,
its own client. Addon interface number is `16001`; the table-of-contents file is
named `ForeverCompendium_Forever.toc`. Classic Era addons are not guaranteed to
work, so everything is written and tested against Forever.

**No internet in game.** An addon cannot fetch anything while the game runs. All
data ships inside the addon and is refreshed by publishing a new version.

**Wowhead cannot be the bulk data source.** Wowhead has no data feed. Another
Forever addon states that Wowhead's terms forbid scraping; the terms page could
not be loaded to confirm this first-hand. Either way, copying their database may be needed, but we may need to find a workaround to make it happen.

Where this stands (Claude's position, open for the owner): the facts a Wowhead
page shows for a quest, item, or recipe (who gives it, where, what it needs,
what it rewards) are game facts. The same facts are in the game's own data
tables and in ForeverDB, which we are allowed to use, so a page here can carry
the same information as the Wowhead page without taking it from Wowhead. What
cannot be reproduced that way is Wowhead's own writing: user comments and
written guides. Claude will not build a tool that pulls pages off Wowhead in
bulk while their terms are unread and reported to forbid it. Two things would
change that: the owner reads the terms and they allow it, or Wowhead gives
permission. Until then every page links to its Wowhead page instead.

**No live position inside dungeons.** The game blocks addons from reading the
player's exact position inside instances. An existing Forever addon (Noobs
Forever Dungeon Mapper) confirms this and works around it by reading the name of
the area the player is standing in. So "where am I" in a dungeon means "this room
or wing is highlighted", not a moving dot. The minimap still shows the live dot.

**Professions in Forever.** Twelve professions, 300 skill cap, fixed material
lists as in Classic, plus 600 to 900 new recipes and some reworked old ones.
Professions have their own window. New systems exist around them (campsites,
blueprints, Legacy). Classic-era recipe knowledge cannot be assumed correct but can be assumed to probably be correct. 
So pages carry one of three labels: "checked in Forever", "from Classic, not
rechecked", or "unverified".

**Open data exists.** ForeverDB is a GPL-3.0 database addon built for other
addons to depend on. It holds quests, quest givers and enders, NPCs, items, drop
sources with chances, vendors and prices, spawn locations, dungeon entrances,
which NPCs are inside which dungeon, trainers, and the list of recipe spells per
profession. It rebuilds twice a day from open sources and from the game's own
data tables. Those game tables are published as CSV exports on wago.tools.

## Approaches considered

**A. Depend on ForeverDB, add our own small data packs. (Chosen.)**
ForeverDB supplies quests, NPCs, items, sources, vendors and locations. We
generate two extra packs from the game's own data tables: recipes (materials,
skill levels) and dungeons (boss lists, encounter IDs). We hand-write only what
no database holds: dungeon routes, boss notes, and page layout. Cost: we rely on
someone else's addon staying maintained, and the player installs two addons.

**B. Build our own complete database.** Pull every table ourselves from
wago.tools and the open sources ForeverDB uses. Full control and a single
install, but it duplicates months of someone else's work and makes data upkeep
the main job forever. Worth revisiting only if ForeverDB is abandoned.

**C. Hand-written pages only.** No database; every page typed by hand. Simple
and exactly as plain as we want, but it can never cover 6,000 quests or 1,500
recipes, and it goes stale with every patch.

**On hold: copy Wowhead's data.** Not built unless the terms allow it or Wowhead
gives permission; see Constraints.

A was chosen because it gets complete coverage on day one and leaves our effort
for the parts that make this addon different: plain pages, dungeon routes, and
the suggested row. (Claude's call; the owner asked for the open decisions to be
made on their behalf.)

## How Wowhead is used

- Every quest, item, NPC, and recipe page has a "Wowhead" button. Addons cannot
  open a browser, so the button shows the page address in a box, already
  selected, ready to copy.
- Hand-written content (boss notes, dungeon routes) is checked against Wowhead's
  Forever pages before it ships, and written in our own words.
- Each page footer reads, for example: `Source: game data + ForeverDB · checked
  on build 1.60.1 · Wowhead`.

## What you see

One window, opened with `/fc`, a key binding, or a minimap button. Movable,
remembers its place, closes with Escape.

The sketches below show layout only. The names, numbers, and steps in them are
placeholders, not checked game data.

```
+--------------------------------------------------------------------+
|  FOREVER COMPENDIUM                         [ search...        ] X |
+-----------+--------------------------------------------------------+
| SUGGESTED | Suggested for you right now                            |
|           | [The Deadmines - you are inside]  [Tailoring 112 - next|
| Dungeons  |  steps]  [Westfall - 3 quests in your log]             |
| Crafting  +--------------------------------------------------------+
| Professions                                                        |
| Quests    |                  (the open page)                       |
|           |                                                        |
| Favourites|                                                        |
| Recent    |                                                        |
+-----------+--------------------------------------------------------+
| Source: game data + ForeverDB · build 1.60.1          [ Wowhead ]  |
+--------------------------------------------------------------------+
```

Search covers every section by name. Any page can be starred as a favourite.

### "You are here" strip

A single line at the top of the open page area, always showing the character's
situation, each part clickable to its page:

```
YOU ARE HERE   The Deadmines · next boss: Gilnid   |   Level 22   |   Tailoring 112 · Skinning 95   |   Tracking: The Defias Brotherhood
```

- In a dungeon: the dungeon and the next boss not yet killed.
- Outside: the zone.
- Level and both professions with current skill.
- The quest you are tracking, or the nearest one in your log.
- If you have pinned a recipe: the first material you are still missing and
  where to get it.

### Suggested row

Up to three pages, chosen from the character's situation. Rules, highest first:

| Situation | Suggested page |
|---|---|
| Inside a dungeon | That dungeon, opened on the map |
| A profession window is open | That profession's "next steps" |
| Just learned a profession, or skill went up into a new band | That profession |
| In a zone with quests in your log | That zone's quest list |
| A dungeon's level range matches yours and its entrance is in this zone | That dungeon |
| Gathering skill matches the current zone | The gathering page for that zone |

The row only changes what is offered inside the window. It never opens the
window, prints to chat, or plays a sound.

### Craft request alert

The one thing the addon shows while its window is closed.

- It watches Trade and General chat for people asking for something you can
  make: a linked item that one of your known recipes produces, or a request
  for your profession by name ("LF enchanter", "any blacksmith?").
- When it finds one, a small button appears near the minimap: who asked, and
  what for. No sound by default. It fades after 30 seconds.
- Clicking it whispers that player a ready-made message you can edit in
  settings, for example: "I can make [Heavy Armor Kit] for you. Your mats or
  mine?" A second click target opens the recipe page.
- It never replies on its own. A reply is only ever sent by your click.
- The same player asking for the same thing is shown once per few minutes.
- Settings: on or off, which channels, sound on or off, the message text.
  On by default, because the owner asked for it.

### Trading help pages

Short hand-written pages under Crafting, one per situation, on how a craft
trade works between players and what is considered polite: who supplies
materials, how the enchanting trade slot works, tipping, what to say. The
alert button and each recipe page link to the relevant one. Written in our own
words, labelled "from Classic, not rechecked" until tried in Forever.

### Auction prices

The addon does not scan the auction house. If the Auctionator addon is
installed, material lists show its last known price per item and a total, and
the profession levelling path uses those prices to pick the cheapest recipe.
Without Auctionator, everything works and "cheapest" falls back to "fewest
materials".

### Dungeon page

```
THE DEADMINES            levels 17-26 · Westfall, Moonbrook        [Map] [Bosses] [Getting there]

  +------------------------------------------+   BOSSES IN ORDER
  |                                          |   1  Rhahk'Zor            done
  |     (map of the dungeon)                 |   2  Sneed's Shredder     done
  |     1 -- 2 ---- 3                        |   3  Gilnid               next
  |               [YOU ARE IN: Goblin        |   4  Mr. Smite
  |                Foundry]    \             |   5  Captain Greenskin
  |                             4 -- 5 -- 6  |   6  Edwin VanCleef
  +------------------------------------------+

  TO REACH GILNID
  1. From Sneed's room, take the door on the far side.
  2. Follow the tunnel down to the foundry.
  3. Gilnid stands on the platform at the back.

  GILNID - what to do
  - Kill the two goblin helpers first.
  - Nothing else to watch for.
```

- **Map:** numbered boss pins in the usual kill order. The area you are standing
  in is highlighted, using the area name the game reports. No moving dot, because
  the game does not allow it; a line under the map says so once and points to
  the minimap.
- **Bosses:** ticked off automatically when the game reports the kill. "Next" is
  the first boss not yet ticked.
- **Route:** short numbered steps from the previous boss (or the entrance) to the
  next one. Hand-written.
- **What to do:** two to four plain lines per boss. Hand-written.
- **Getting there:** where the entrance is in the world, shown on the zone map,
  and which quests send you to this dungeon.
- **Map art:** if the Forever client ships its own dungeon maps, use them. If it
  does not, draw simple room-and-corridor diagrams of our own. The first build
  task checks which case applies.

### Crafting page (one recipe)

```
HEAVY ARMOR KIT          Leatherworking 150 · makes 1

  Skill-up chance:  orange 150 · yellow 170 · green 180 · grey 190

  YOU NEED                         HAVE    WHERE TO GET IT
  5  Heavy Leather                 3/5     Skinning, beasts level 30-40  [zones]
  1  Fine Thread                   0/1     Sold by trade vendors: nearest is
                                           Nina Lightbrew, Stonetalon Peak  [show on map]

  HOW YOU LEARN IT
  Trainer, skill 150 · nearest: Una, Thunder Bluff  [show on map]

  USED IN
  (nothing)                                                [ Wowhead ]
```

- The "have" column counts the character's bags, and the bank as last seen.
- "Where to get it" picks the most practical source first: vendor, then crafted
  from something else (links to that recipe), then gathering, then drops with the
  best chance.
- The crafting section's front page answers two questions: "what can I make
  right now with what I'm carrying" and "what am I missing for recipe X".

### Profession page

```
TAILORING                your skill: 112 / 150  (Journeyman)

  NEXT STEPS
  112 -> 125   Make 13 x Double-stitched Woolen Shoulders
               Shopping list: 39 Wool Cloth (have 12), 26 Fine Thread (have 0)
  125          Visit a trainer for Expert (skill cap 225) · nearest: [show on map]
  125 -> 145   Make 20 x Bolt of Silk Cloth ...

  [Full path 1-300]   [All recipes]   [Trainers]
```

- The levelling path is calculated from the recipe data: for each skill band,
  the recipe that stays orange or yellow and costs the least. With Auctionator
  installed, cost is its prices; without it, "cheapest" means "fewest and most
  common materials". A hand-written override list fixes bands where the
  calculation picks badly.
- Gathering professions get a zone list by skill range instead of a recipe path.
- Forever's new profession systems (campsites, blueprints, Legacy) get one
  plainly written page each, once verified in game.

### Quest page

```
THE DEFIAS BROTHERHOOD (part 3 of 7)      level 18 · Westfall

  GET IT FROM   Gryan Stoutmantle, Sentinel Hill          [show on map]
  DO THIS       Escort the Defias Traitor to the hideout in Moonbrook.
  HAND IN TO    Gryan Stoutmantle, Sentinel Hill
  REWARD        1,150 experience · choice of 2 items

  BEFORE THIS   The Defias Brotherhood (part 2)
  AFTER THIS    The Defias Brotherhood (part 4)            [ Wowhead ]
```

The quest section's front page is the current zone: quests in your log,
quests you can pick up here, and quests already done.

### "Show on map"

Opens the world map on the right zone with a pin. If the TomTom addon is
installed, also sets its arrow. No arrow of our own in the first version.

## Look and feel

The owner wants a designed interface, using the design skills installed in this
workspace. Those skills produce web designs; WoW interfaces are built from image
files and fonts, with no web styling. So the work is two steps:

1. Design the window and the four page types as browser mockups, and have the
   owner pick a direction.
2. Rebuild the chosen design in the game from custom textures, a bundled font,
   and a small set of reusable parts (panel, heading, table row, chip, button).

The design must stay within what the game can draw: flat panels, sliced borders,
solid and gradient fills, icons, one or two font families. No blur, no shadows
beyond simple textures.

## How it is built

**Addons shipped**

| Folder | Loads | Holds |
|---|---|---|
| `ForeverCompendium` | at login, tiny | window, pages, suggested row, search, settings |
| `ForeverCompendium_Data` | on first open | recipe pack, dungeon pack, hand-written content |
| `ForeverDB` (third party) | on first open | quests, NPCs, items, sources, vendors, locations |

ForeverDB is a required dependency, installed alongside. It is never copied into
our addon.

**Layers inside the addon**

1. *Data access.* One module that answers questions like "sources for item X" or
   "recipes for profession Y". It is the only code that knows ForeverDB's table
   shapes, so a change in ForeverDB is fixed in one place.
2. *Character state.* One module that tracks zone, sub-area, level, professions
   and skill, bag and bank counts, quest log, and bosses killed this run.
3. *Suggestions.* Takes character state, applies the rule table above, returns
   up to three pages.
4. *Pages.* One template per page type. A template receives plain data and
   draws it. Templates never query the game or the database directly.
5. *Window.* Navigation, search, favourites, recents, the footer, the "You are
   here" strip.
6. *Chat watcher.* Reads Trade and General chat, matches requests against the
   character's known recipes, and raises the alert button. The matching is
   plain logic with no drawing code; the button is a separate small part.
7. *Prices.* A thin adapter that asks Auctionator for a price if it is
   installed and returns nothing if it is not.

Layers 1 to 3, the chat matching, and the price adapter hold no drawing code,
so they can be tested outside the game.

**Data build tools** (run on the developer's PC, not in game)

- Download the Forever client tables from wago.tools for the current build.
- Generate the recipe pack: recipe, profession, skill thresholds, materials,
  item made.
- Generate the dungeon pack: dungeons, level ranges, bosses, encounter IDs.
- Compile hand-written content (routes, boss notes, overrides) from plain text
  files in the repository into Lua.
- Stamp every pack with the game build it came from.

**Saved between sessions:** window position and size, favourites, recent pages,
pinned recipe, last seen bank contents, alert settings and message text.

**Source record.** A file in the repository lists every outside source (data
table, database, website page used for checking), what it feeds, and when it
was last refreshed or checked. The build tools update it.

**Licence:** GPL-3.0, to match the data it is built on.

## Order of work

This is four projects sharing one window. Each gets its own build plan.

1. **Window, crafting, and professions.** Fully data-driven, so it proves the
   window, the page templates, the data tools, the "You are here" strip, and
   the suggested row end to end. It also answers "what do I get to craft this"
   for every recipe at once. Includes Auctionator prices.
2. **Craft requests.** The chat alert, the reply button, and the trading help
   pages. Second because it needs the recipe data from project 1 and nothing
   else.
3. **Dungeons.** Needs hand-written routes and notes per dungeon. Start with the
   five lowest-level dungeons, then add the rest in level order. Each dungeon
   page is marked "unverified" until someone has walked it in game.
4. **Quests.** Leans on ForeverDB. Last, because Questie already covers the
   urgent part of this need.

## How we know it works

- Layers 1 to 3 and the data tools have automated tests that run outside the game.
- Each page type has an in-game checklist the owner runs: open it on three known
  examples and compare against the game and Wowhead.
- Dungeon pages are verified by walking the dungeon once.
- A page that fails a check is fixed or labelled unverified. It is never left
  looking verified.

## Decisions made on the owner's behalf

The owner asked for open questions to be answered professionally. Each of these
is Claude's call and can be overruled:

1. Wowhead is the linked reference on every page. Copying its data is on hold
   (see Constraints); the same facts come from game tables and ForeverDB.
2. ForeverDB is a required companion addon.
3. Dungeon "where am I" is an area highlight, because a live dot is not possible.
4. Crafting and professions are built first, craft requests second, dungeons
   third, quests fourth.
5. Levelling paths are calculated from recipe data with hand-written overrides,
   using Auctionator prices when that addon is installed.
6. No raids, no levelling route, no languages besides English in version one.
7. No arrow of our own; map pin plus TomTom if installed.
8. Hand-written boss notes are two to four lines, not full strategy guides.
9. The look is chosen from browser mockups before any interface is built.
10. GPL-3.0 licence.

## Changes after the owner's edits

The owner's edits added: the "where you are" display, a craft request alert
with a quick reply, trade etiquette help, use of an auction addon's prices,
tracking of in-game and website information, and a softer rule on scrolling
and on Classic knowledge. Claude's follow-on changes, each open to overrule:

1. Added the "You are here" strip to carry the "where you are" display.
2. Specified the craft request alert: a small button, no sound by default,
   never replies without a click, on by default.
3. Added trading help pages under Crafting.
4. Named Auctionator as the auction addon and made it optional.
5. Read Goal 5 as character tracking in game plus a source record out of game.
6. Added the three page labels ("checked in Forever", "from Classic, not
   rechecked", "unverified").
7. Made craft requests its own project, second in the order.
8. Kept the owner's sentence on copying Wowhead and added Claude's position
   beneath it: not built while the terms are unread.

## Owner's decision on existing addons (2026-11-26)

"This addon would replace all of them except Questie and Forever Journal
probably. You can take inspo from them though."

What that changes in this document (Claude's working-through, open to overrule):

- **Crafting, professions, dungeon maps and routes are ours.** The compendium
  replaces Mastercraft, Profession Shopping List, and Forever Dungeon Routes.
- **Quests stay with Questie.** No quest pages of our own. The "You are here"
  strip still names the quest you are on. The Quest page and quest project
  described elsewhere in this document are dropped.
- **Boss and loot detail stays with Forever Dungeon Journal.** Our dungeon page
  keeps the map, where you are, the boss order, and the route; a button opens
  the Dungeon Journal (`/dj`) for loot and boss detail.
- **Inspiration, within each addon's licence.** Mastercraft is "all rights
  reserved": we may learn from how it behaves but copy none of its code or
  data. Forever Dungeon Routes is MIT: its dungeon floor, room, and route data
  may be reused with credit. Profession Shopping List is GPL-3.0, compatible
  with ours.
- **ForeverDB is used when building, not when playing.** Our build tools take
  the facts the crafting pages need (vendors, drops, gathering spots, trainers)
  from ForeverDB's published files and ship them inside our own data addon,
  with ForeverDB's licence files. The player installs nothing extra. This
  replaces "ForeverDB is a required companion addon" above.
- **Order of work is now:** 1 window, crafting, professions; 2 craft requests;
  3 dungeons.

## Found while planning (2026-11-26)

Checked on the owner's PC before writing the build plan.

- The owner's Forever install (`C:\Program Files (x86)\World of Warcraft\_forever_`)
  already has addons covering most of this design: Mastercraft (profession
  guides, recipe pages, material tracking across bags, bank and alts, auction
  prices, gathering nodes), Forever Dungeon Routes (dungeon maps, routes, boss
  order, notes, bosses tick themselves off, room highlight from the area name),
  Forever Dungeon Journal (bosses, loot, dungeon quests), Questie, TomTom,
  Auctionator. ForeverDB is not installed.
- Not found in any of them: one front door that says which of these to open
  right now, a chat alert with quick reply for craft requests, and trade
  etiquette help.
- Forever runs on the modern game's addon system (the same family as retail
  12.1.5), not Classic's. Project constant `WOW_PROJECT_CAMELOT`.
- The game's data tables are downloadable from wago.tools, product `wowf`,
  build 1.60.1.71139 at the time of checking.

- Recipe facts checked in the game tables for build 1.60.1.71139: 2,513
  recipes across the twelve professions, each with materials, the item made,
  and the skill levels where it turns yellow and grey. The skill needed to
  learn a recipe is in the game tables only when a recipe item teaches it.
  For the rest, the owner pointed out that other addons already have it: the
  What's Training addon (MIT licence, installed on the owner's PC) ships
  Forever recipe data with the skill needed, how each recipe is learned, and
  trainer cost. It covers 2,151 of the 2,491 recipes and is reused with
  credit. The remainder shows "not recorded yet".
- The owner will review the look later; the first build uses a plain default
  theme, and the mockups come after the addon works.

Options put to the owner: (A) a hub that sits on top of the installed addons,
(B) the full compendium as designed above, (C) the hub first, then our own
pages only where an existing addon's page is not plain enough. The owner chose
B, keeping Questie and Forever Dungeon Journal (see the section above).

## Wiki-style linking (owner's request, 2026-11-26)

"The guide should be like a wiki, everything is clickable, for instance, you're
in profession tailoring tab, you hover over the icon for a needed mat and a
search button appears, you click it or upon hovering it shows immediately where
it comes from, how much is in my bag or bank. It shows it is dropped by lets
say, Fel Interloper, it shows the level of that creature, where it's located,
and its chances of dropping it. You can click on Fel Interloper to bring up
info on that, you can click on Blasted Lands for instance, the location, and
learn more about that, and on that page there should be directions based on
where I am at the moment. Essentially it's a true compendium like I said in
the beginning."

What that means in this design (Claude's working-through, open to overrule):

- **Everything is a link.** Every item, recipe, creature, zone, and profession
  name anywhere in the window opens that thing's page; Back returns.
- **Hover card.** Hovering a material's icon shows where it comes from (the
  first three sources) and how many are in bags and bank. Clicking opens the
  item's page.
- **Item page.** Every source with clickable creature and zone names and drop
  chances, what makes it, what it is used in.
- **Creature page.** Level, elite or rare, where it is, what it drops and the
  chance, what it sells or teaches.
- **Zone page.** Level range, continent, what can be gathered there, who is
  there, and directions from where the character stands.
- **Directions start as a heading.** "Blasted Lands is south-east of you,
  about 2,400 yards", or which continent it is on, plus a map pin.
- **Coverage is the full database.** Asked whether to ship everything, the
  owner said: "the full database is fine, I have the space on my computer and
  it can handle processing." The data addon therefore covers every item and
  every creature the open database knows, not only what crafting touches.
  Quests are not included; Questie keeps that job.
- **Travel routes are wanted.** The owner: "I would like real travel route
  guidance too yes." That is the next project after this one (see "Order of
  work"); until it is built, directions stay a heading and a distance.

## Profession window helper (owner's request, 2026-11-26)

"A pop up that comes up when you open up a profession window, that shows you
what is the best and cheapest thing to skill up to make, how many you should
make, and what the next recipe will be ... an optional drop down or hover
extension maybe or question mark button that shows more details like where to
get each mat, what vendors or trainers have it, or what Auctionator says it is
going for right now. And it should have a button that lets you craft what you
need to make of that item until it's no longer useful and it moves to the next
craft that actually provides skill up."

A small panel beside the game's profession window, shown only while that
window is open. The owner approved this description ("perfect"):

```
+------------------------------------------------+
| Tailoring 30 / 75                        [?] x |
| Make 25 x Bolt of Linen Cloth                  |
|   1 -> 26 · orange · you can make 6 now        |
| [ Craft 6 ]                                    |
| Next: 25 x Linen Cloak (26 -> 47)              |
| Full path                                      |
+-- shown when ? is on --------------------------+
| 50 Linen Cloth   12/50   Dropped by ...        |
|                          Auctionator: 1s 20c   |
| Materials still to buy: 45s 60c                |
+------------------------------------------------+
```

- The best thing to make now, how many, how many the bags allow, and the next
  recipe after it.
- The `?` button opens details per material: where to get it, the nearest
  vendor, and the vendor or Auctionator price. It remembers its state.
- The Craft button makes as many as are needed and affordable from the bags.
  When the recipe stops being the best one the addon stops the crafting and
  the panel shows the next recipe. The game only lets an addon start crafting
  from a click, so the player presses Craft again for the next recipe.
- Enchantments are not batch-crafted (they need a target item); the panel says
  what to cast.
- Without Auctionator, "cheapest" means fewest materials.
- On by default; `/fc helper` turns it off. Draggable; otherwise attached to
  the right edge of the profession window.
- This is the second thing allowed to appear without the player opening the
  Compendium window, alongside the craft request alert. The anti-goal on
  nagging otherwise stands.

## Projects after this one (as of 2026-11-26)

1. **Travel routes.** Step-by-step guidance from where the character stands to
   a zone, creature, or vendor: which flight path, boat, zeppelin, or portal to
   take. Needs its own design: the flight network and what the character has
   unlocked, boat timetables, hearthstone and class teleports. The open travel
   data (Shortest Path Forever, GPL-3.0, carried in ForeverDB) is the starting
   point.
2. **Craft requests.** The chat alert, quick reply, and trading help pages.
3. **Dungeons.** Maps, routes, where you are in a dungeon.

## Left to the builder

- Read ForeverDB's files to learn the exact shape of each table; the README
  describes them only loosely.
- Confirm against the Forever API reference (warcraft.wiki.gg, patch 1.60.1)
  which functions exist for professions, bags, the quest log, map pins, and
  boss-kill events. Do not assume Classic Era or modern behaviour.
- Check whether the Forever client has its own dungeon map art; choose client
  maps or our own diagrams accordingly.
- Confirm the Wowhead address pattern for Forever pages.
- Confirm the wago.tools product name and export addresses for Forever tables.
- Find the owner's Forever AddOns folder and link this repository into it for
  testing.
- Choose test tooling for Lua outside the game.
- Confirm Auctionator has a Forever version and how another addon asks it for
  a price.
- Confirm how the Forever client delivers Trade and General chat to addons and
  what an addon may send in reply to a click.

## Open risks

- **ForeverDB goes unmaintained.** The data access layer isolates it; approach B
  is the fallback.
- **The game is three weeks old.** Data and the addon API may still change with
  patches. Build stamps on every pack make stale data visible.
- **Hand-written dungeon content is slow.** It is the only part that does not
  scale by itself. Shipping dungeons in level order keeps it useful while
  incomplete.
- **Wowhead's terms are unread.** Linking to their pages is ordinary use, but the
  terms should be read before publishing the addon.
- **Craft request matching can misfire.** People phrase requests many ways. A
  linked item is a reliable signal; a profession name in a sentence is not.
  Start strict (linked items and a short list of phrases) and widen from real
  chat the owner sees.

## Sources

- Blizzard announcement: https://worldofwarcraft.blizzard.com/en-us/news/24302093
- Patch 1.60.1 API changes: https://warcraft.wiki.gg/wiki/Patch_1.60.1/API_changes
- ForeverDB: https://github.com/foreverfraddons/forever-db
- Noobs Forever Dungeon Mapper: https://github.com/rickbme/noobs-forever-dungeon-mapper
- Profession changes: https://overgear.com/guides/wow-forever/professions-changes/
