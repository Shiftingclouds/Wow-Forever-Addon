# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

One player: the owner, who plays World of Warcraft: Forever. Confirmed 2026-12-21: "just for me". The code is public on GitHub, but other players do not shape decisions, and nothing has to explain itself to a stranger.

They open it in the middle of playing, because they are stuck: "I'm confused, where do I go, what do I do, how do I do it." The jobs, in their terms:

- **Craft:** what to make next, what it needs, how many I have, where to get the rest.
- **Get through a dungeon:** where I am, which boss is next, how to reach it, how to recover when lost.
- **Farm and sell:** where a material is found near me, and what it is worth.
- **Travel:** the real steps to a zone, creature, vendor or dungeon.
- **Look something up:** any item, creature, zone, recipe or profession.

## Product Purpose

Forever Compendium puts the answer inside the game, in place of leaving it to dig through a website.

**It is a guide first** (confirmed 2026-12-21). When telling the player their next step and being a place to look things up pull in different directions, the next step wins and the reference pages back it up. This replaces "a book, not an assistant" in the first design spec.

It succeeds when:

- the next step is visible without working it out;
- the first screen of a page holds the answer;
- the advice is something this character can do now;
- coming back after a break, the goal is still there with what it still needs.

## Positioning

The advice and the reference are one thing. A next step is worked out from the character's own skill, level, bags, bank, other characters and known flight points, and the items, recipes, creatures and zones it names open their own pages, which show where the facts came from.

It is meant to replace Mastercraft, Profession Shopping List and Forever Dungeon Routes for the owner. It leaves quests to Questie, and boss and loot detail to Forever Dungeon Journal.

## Operating Context

- **What it is:** a game addon written in Lua (interface `16001`), drawn by the game client on a Windows PC. It is not a website. `web` above is only the closest value Impeccable accepts; browser tools apply to the pages in `design/mockups/`, not to the addon.
- **Where it appears:** a window opened by `/fc`, the minimap button, the game's AddOns menu or a chosen key; a helper beside the game's profession window; a guide panel inside dungeons.
- **Works with, never requires:** Auctionator (auction prices), TomTom (map arrow), Syndicator (what other characters hold).
- **Who can check it:** whoever builds it cannot start the game. Tests cover logic and layout outside the game; only the owner can confirm real behaviour, using `docs/checklists/project-1-acceptance.md`. That list does not cover the newer copy's features; their checks are under "What to check in the client" in that copy's `CREATIVE_DIRECTION.md`.
- **Two versions exist (2026-12-21):** the version installed in the game comes from a separate working copy and is newer than this repository. Its work is not committed. The capabilities below describe the installed version and mark what this repository lacks.

## Capabilities and Constraints

**Built**

- Recipes, materials and levelling paths for the crafting professions; trainers; gathering places.
- Pages for items, creatures, zones, recipes, professions and dungeons. Item, recipe, creature, zone and profession names are links; boss names and the stops in travel steps are not yet.
- One pinned recipe, which stays until the player unpins or replaces it.
- Travel steps by flight path, boat and zeppelin.
- Profession helper: what to make now and next, with a Craft button.
- Dungeon guide: floor maps for 34 dungeons, with a route and boss order for 31. Dire Maul North, Maraudon and Stratholme have maps only.
- Five themes, a window size setting, favourites, recent pages, search.

**Built, but not in this repository yet**

- Farms & gold: farming spots, material prices, craft margins, a saved list, timed runs.
- Pinned batches: a pin can be a number of crafts, with a plan card naming the next missing material and its own mode in the profession helper.
- "I'm lost": recovery by landmark. Checked routes exist for Ruins of Lordaeron, Shadowfang Keep and Deadmines only.
- Painted artwork, search by category (dungeons included), and a Suggested page that leads with the pinned batch, or with the current zone or dungeon when nothing is pinned.

**Asked for, not built**

- An alert when someone in chat wants something the owner can craft, with a quick reply, and short pages on trading manners.
- A "your level" grade. An item's page says whether each source is feasible for this character, and each profession's main page sorts what to farm into easy, with effort, or near impossible without a group. The installed version has only a "My level & skills" filter on farm sites.

**What the game does not allow**

- No internet. All data ships with the addon and changes only when it is rebuilt.
- An addon cannot open a browser, so it hands over a Wowhead address to copy: from a box, or straight to the clipboard if the game allows it (unconfirmed).
- An addon cannot read the player's position in a dungeon. The game itself should be able to draw a marker, only on floors it has a map for; this is not yet confirmed inside a dungeon. Never draw a guessed position.
- Crafting starts only from a click. Enchantments are cast from the profession window.
- The interface is flat colour, simple gradients, lines, images and fonts. No blur, no soft shadows.
- New files need a full game restart, not `/reload`.

**Scope**

- No quest pages: Questie keeps that job.
- For the first version, English only and no raids. This was the builder's call and can change.

**Sources and licences**

- GPL-3.0. Sources and licences are credited in `README.md`. `content/sources.json` is incomplete: it lacks Forever Dungeon Routes, OpenMap and the fonts.
- Wowhead is linked to, never copied, unless its terms or its owners allow it.
- Nothing is copied from Mastercraft (all rights reserved).
- The hand-drawn dungeon maps in Forever Dungeon Routes belong to their artist and are not used without permission.

**Words to keep**

- "Marker" or "dot" for the player's position, never "arrow".
- "From Classic, not rechecked" and "not recorded yet" for facts that are not confirmed.

## Brand Commitments

- **Name:** Forever Compendium, opened with `/fc`.
- **Voice:** plain and short. It says what is missing, with the number, and where to get it.
- **Manners:** it never sends a message or plays a sound on its own. Chat lines appear only in reply to something the player did, or once to report an error in the addon itself.
- **Other addons** are inspiration for feel only, never for layout, colours or artwork.

The look is recorded in `DESIGN_MEMORY.md`, not here; the newer copy adds `CREATIVE_DIRECTION.md`. Where either conflicts with the accessibility rules below, the rules win.

## Evidence on Hand

- **Data pack, game build 1.60.1.71139:** 2,247 recipes across 12 professions, 34 dungeons, about 26,800 items and 11,000 creatures. This repository's pack was built 2026-12-02; the newer copy's was built 2026-12-14 and adds farming spots for 251 materials.
- **Tests, run 2026-12-21:** 813 pass in this repository, 865 in the newer working copy.
- **Seen in the game:** the owner played with the first look on 2026-11-29 and has reported fixes since. No completed checklist is on record, so treat anything unticked there as unconfirmed.
- **Does not exist, so never invent it:** other users, reviews, ratings, download numbers, a release on an addon site.

## Product Principles

1. **Next step first.** One instruction leads. Detail sits behind it.
2. **Advice must fit this character.** Never suggest what their level, skill or reach rules out.
3. **The player chooses the goal.** Looking something up never changes it.
4. **Never present a guess as a fact.** Say what is unconfirmed, and what each number measures.
5. **Stay quiet until needed.** Besides the minimap button, only the profession helper, the dungeon guide and the planned craft alert may appear without being opened, and each can be turned off.

## Accessibility & Inclusion

Requirements for every screen, confirmed 2026-12-21:

- **Comfortable text size.** Nothing needed to act may be tiny, and size must be adjustable everywhere.
- **Never colour alone.** A number or words always carry the same meaning.
- **One thing at a time.** Each screen has one clear focus, with little competing beside it.

Already held by tests, in all five themes: body text has at least 12:1 contrast with the background, and dim, link, status and skill colours at least 4.5:1.

**Known gaps**

- The profession helper and the dungeon guide, the two panels that give the next step, ignore the size setting. Their main lines are 13 to 15, but tips, counts and other supporting lines use the smallest text (12).
- On the dungeon map, finished, next and remaining bosses are told apart only by colour.
