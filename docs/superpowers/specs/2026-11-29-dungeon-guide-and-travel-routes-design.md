# Dungeon guide and travel routes: design draft

Drafted 2026-11-29 for the owner to edit. Decisions marked **(my call)** are mine and can be overruled.

## What the owner asked for

- "build travel routes and dungeon help that is easy so i know exactly what to do and where to go each dungeon"
- "since we can't track where i am in a dungeon instance, you'll have to find a workaround to that because i still get lost in dungeons"
- About Forever Dungeon Routes, which they have installed: "that addon has the same issue, it doesn't show where i am"

Why: the owner gets lost inside dungeons even with a map addon that draws the route. A route on a map does not help if you cannot tell where you are on it.

## The position dot (corrected 2026-11-29)

My first draft said no addon can show where you are inside a dungeon. **That was wrong**, and the owner caught it: "i saw an addon add a dot to the map but idk how they did it".

What is true: an addon cannot *read* the player's position inside a dungeon (no coordinates, no facing). What I missed: the game has a built-in map layer, `UnitPositionFrame`, that *draws* the player and the group on a map by itself. An addon can create one, tell it which map it is showing, and lay it over its own map picture. The game then draws the arrow in the right place without ever telling the addon where that is. The owner's OpenMap addon does exactly this (its `Map/Nav.lua`), which is very likely the dot they saw.

So the guide gets a real "you are here" arrow, drawn by the game, on top of our route.

Limits, stated plainly:

- **It needs the game to have a map of that dungeon floor.** The classic dungeons do. The new Forever dungeons do not (Forever Dungeon Routes uses an artist's pictures for those), so they get the step-by-step guide without an arrow.
- **The addon still cannot read where the arrow is.** The arrow is for the owner's eyes. Moving the step list along still relies on boss kills, room names and the "next step" key.
- **Not yet confirmed inside a dungeon.** I have seen the feature used on a world map in the owner's addons, not in a dungeon, and I cannot run the game. If the game refuses to draw it in dungeons, the guide still works as a step list. The acceptance checklist asks the owner to confirm.

## What the game does tell an addon inside a dungeon

| Signal | What it gives | How reliable |
|---|---|---|
| Which dungeon and which map level | The floor you are on | Certain |
| Boss killed, boss fight started | You are at that boss | Certain |
| The room name the game shows under the minimap | You are in that room, where the dungeon has named rooms | Certain, but many stretches have no name |
| The game's own position layer | An arrow drawn on our map where you stand (classic dungeons) | Drawn by the game; the addon cannot read it |
| What you tell it (a button or key press) | Exactly what you say | Certain |

Not readable by the addon: position, facing, distance walked, anything from the minimap picture.

## Goals

1. Inside a dungeon, the owner always sees one instruction: what to do now and which way to go, in words, with a picture.
2. The guide moves on by itself wherever the game allows, and with one key press where it does not.
3. When the owner is lost, one click gets them an answer to "where am I and which way back".
4. Getting to the dungeon, and to any zone, creature or vendor, is a route of real steps: which flight path, boat, or zeppelin.

## Not goals

- Following the owner by which creatures they fight. The owner: "creature based isn't reliable." Dropped.
- Boss tactics beyond one line per boss, and loot tables. Forever Dungeon Journal keeps that job.
- Raids, in the first version.
- Quests. Questie keeps that job.

## Anti-goals

- A big map the owner has to read to work out what to do. The instruction comes first; the map is support.
- Guessing a position and showing it as fact. Where the guide is unsure it says so and asks.
- Chat messages or sounds nobody asked for.

## Part 1: the dungeon guide

### What you see

A small panel that appears when you enter a dungeon (like the profession helper; an `x` hides it until the next dungeon, and `/fc dungeon` turns it off for good):

```
DEADMINES                         2 / 6 bosses
You are: after Sneed's Shredder, in the Mast Room
------------------------------------------------
NEXT   Gilnid
Go     South out of the Mast Room, down the ramp,
       then east into the Goblin Foundry.
       About 90 yards.
Tip    Kill the two Goblin Craftsmen first.

[ map piece, north up like your minimap,      ]
[ this stretch of the route drawn bright       ]

[ Done, next step ]   [ Back ]   [ I'm lost ]
```

- **One instruction at a time.** The route is cut into short legs: boss to boss, with extra stops at doors, ramps, forks and level changes.
- **Directions are compass words** ("south", "east") because the minimap inside a dungeon is always north-up and does work. The map piece is drawn north-up at about minimap scale, so its shape matches what the minimap shows.
- **The full dungeon page** in the Compendium (search, or click the panel title) lists every step, the entrance and how to travel there, and the whole map.

### How it follows you

The arrow shows where you are. The step list moves on by, in order of trust:

1. **Boss killed or engaged:** jumps to that boss. Works even if you do bosses out of order.
2. **Room name:** when the game names the room you walk into, the guide jumps to the leg that enters that room.
3. **You:** the "Done, next step" button, or a key you bind. Always wins.

### "I'm lost"

Opens the dungeon's whole map: every floor, the route, the bosses (done ones ticked), and your arrow where the game can draw it. Under it: the last thing the guide was sure of ("You killed Sneed's Shredder 4 minutes ago"), the room name if the game gives one, and the next step again. Clicking a boss on the map makes it the next stop.

### Where the data comes from

- **Routes, boss stops, boss notes, hints, named rooms, map levels, entrances:** Forever Dungeon Routes by Checkov23, MIT licence. Used with credit; our build tool reads its data files and writes our own. **(my call)** Its hand-drawn maps of the new Forever dungeons belong to Santiago Reyes and are not ours to copy; for those dungeons the first version shows the steps without a picture.
- **Leg directions and distances:** worked out by our build tool from the route lines.
- **The map pictures of the classic dungeons:** the game's own map art, drawn at run time; nothing is copied into the addon.
- **The arrow:** the game's `UnitPositionFrame`.

### Honest limits

- The arrow is only on dungeons the game has a map for. On the new Forever dungeons the guide is steps only.
- The step list does not move on by itself between bosses unless the game names the room; one key press does it.
- Directions are generated from route lines, not written by a person. They will be correct about direction and distance and plain in wording.

## Part 2: travel routes

### What you see

On every zone, creature, vendor, trainer and dungeon page, "Directions" becomes a list of steps from where you stand:

```
To Blasted Lands (about 9 minutes)
1. Fly from Stormwind to Nethergarde Keep.
   Flight master: Dungar Longdrink, Trade District.   [Show on map]
2. Ride south-west, about 400 yards.
```

A step is one of: walk or ride (heading and distance), take a flight path (from, to, who the flight master is), take a boat or zeppelin (which dock, where it goes), use your hearthstone.

### How the route is found

A shortest-path search over a graph of places:

- **Flight points and which connect:** the game's own tables (TaxiNodes, TaxiPath), per faction.
- **Boats and zeppelins:** the game's transport tables where they exist, checked against the open database; a short hand-kept list for anything they miss.
- **Walking:** between places in the same zone or neighbouring zones, straight-line distance at running speed, with a penalty so the search prefers flights for long trips.
- **What you have unlocked:** the game only lists known flight points while a flight master's window is open, so the addon remembers them each time you visit one. **(my call)** Until it has seen your flight map once, it assumes you know every flight point for your faction and says so.

### Honest limits

- Walking legs are straight lines. They do not know about mountains or walls, so "ride south-west 400 yards" can mean going round something.
- Portals, class teleports and the hearthstone are in the second version, except "hearth, then..." which is in the first.

## Approaches considered

1. **Guess a position from signals (creatures fought, time walked) and draw our own dot.** Rejected: it would be wrong most of the time, and the owner already called creature-based tracking unreliable.
2. **A better map only** (what Forever Dungeon Routes does). Rejected: the owner has it and still gets lost.
3. **Step-by-step guide with the game's own position arrow drawn over our route map** (chosen). The arrow answers "where am I"; the steps answer "what now"; and where the game will not draw the arrow it degrades to a plain step list.

For travel: hand-written routes per zone pair (too many, goes stale) against a graph search (chosen).

## Order of work

**(my call)** Dungeon guide first, because that is where the owner is stuck today and its data is ready. Travel routes second; the dungeon page shows the plain heading-and-distance directions until then.

1. Build tool: read Forever Dungeon Routes' data, cut routes into legs, write directions.
2. Dungeon logic: follow by boss, room and button.
3. The panel and the dungeon page, with the map, the route and the game's position arrow.
4. Travel graph and search; directions as steps on every page.

## Left to the builder

- Exact wording rules for generated directions.
- How short a leg is (start: no leg longer than about 80 yards without a stop).
- Panel size and placement, within the Black Glass look.
