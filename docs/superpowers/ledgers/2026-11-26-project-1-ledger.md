# Build ledger: Forever Compendium, project 1

The running record of the build on 2026-11-26 and 27: each task's commits and review result, every decision the builder (Claude) made on the owner's behalf (lines containing "Ruling"), each request the owner made while the build ran, and the minor points that reviews set aside.

```

Spec: docs/superpowers/specs/2026-11-26-forever-compendium-design.md
Branch: feat/project-1 (base 4c72b06 on main). Run Tasks 1-13 and 15; Task 14 (look) deferred by owner.
Shared context for every dispatch: <workspace>/context.md (plan header + controller rulings).
Models: implementers sonnet (opus for Task 10), task reviewers sonnet, final review fable.

## Pre-flight scan

| Tasks | Produces vs consumes | Finding | Ruling |
|---|---|---|---|
| 1 self | git init, .gitignore | repo and .gitignore already made by controller | Ruling: skip git init; keep branch — plan step is redundant — none |
| 1 self | ns.On handler args | test expects handler(23), plan silent on event name | Ruling: handlers get event args only — matches test — rework of Init if wrong |
| 1 vs 5,7,8,9 | fc.game sets ns.Game; Game.lua arrives in Task 8 | ns.Game absent until Task 8 | Ruling: fc.game creates ns.Game if missing — tests need it — none |
| 1 vs 5-13 | bare fc fixture vs "fc has loaded X" | later tests assume loaded modules | Ruling: fc.load_core() loads Core files from the TOC; each test file layers its own fixture — keeps one loader — small conftest churn |
| 1 vs 8,10 | saved variables | plan names ForeverCompendiumDB but no accessor | Ruling: ns.DB() in Init creates defaults — one access point — none |
| 2 self | theme test vs tokens | consistent | none |
| 3 vs 4 | build_recipes(tables, wt, fixes, known_items) | consistent after What's Training change | none |
| 3 self | tests vs real rows | verified against game tables (2331, 2329, 2963, 2387, 7418, 44950) | none |
| 4 vs 5-12 | data pack format, fixture data_small.lua | fixture generated from real data; later test constants verified for the 6 spells | Ruling: data beats test constant; implementer reports mismatch — honesty rule — a test edit |
| 5 vs 8 | Recipes.Status uses Game.Build | stubbed until Task 8 | covered by fc.game ruling |
| 6 vs 9,11 | Sources.For(itemID, zone) | consistent | none |
| 7 vs 9,11,12 | Counts.Missing, Prices.Cost/Format | consistent | none |
| 8 vs 9,11,12 | State.Get shape vs state(...) helper | helper kwargs spread over tasks | Ruling: Task 9 defines state() with the full kwarg list in context.md — one helper — none |
| 9 self | path test numbers | hand-checked: 25 bolts, 15 cloaks; alchemy needs 15/25 so trainer at 1 | none |
| 10 self | Nav location "companion section or Core/Nav.lua" | ambiguous | Ruling: Core/Nav.lua — must be game-free to test — none |
| 10-13 | Owner checks | cannot run the game | Ruling (owner instruction): append to docs/checklists/project-1-acceptance.md, do not block |
| 11,12 vs 13 | Show on map buttons hidden until Task 13 | consistent | none |
| 14 | look and feel | deferred by owner | not dispatched in this run |

## Tasks
Task 1: dispatched (BASE 4c72b06, implementer ae9068c5dec560814, sonnet)
Task 1: implementer DONE_WITH_CONCERNS (a929bf1). Concerns are observations, proceeding to review.
Ruling: commit trailers name the model that wrote the commit (subagent harness requires it) — truthful attribution beats a uniform line — none.
Ruling: `python -m fc_tools.*` needing PYTHONPATH is fixed in Task 3 via editable install — plan commands must work as written — a README line if wrong.
Task 1: review Approved, spec ✅. ⚠️ items checked by controller: .gitignore holds the entries (controller wrote it); trailer per ruling; RED/GREEN in report.
Task 1: minors carried forward — README deploy line needs the editable install (Task 3 fixes); ns.On handlers not pcall-isolated (carry to Task 8); load_core test is thin (later Core files exercise it).
Task 1: complete (commits 4c72b06..a929bf1, review clean)
Task 2: dispatched (BASE a929bf1, haiku)
Task 2: implementer DONE (b52ef2f), review dispatched
Task 2: review Approved, spec ✅. ⚠️ trailer checked (names the writing model); fc.load path proven by 10 passed. Minor: theme test does not catch extra Lua keys (carry to Task 14, which edits both files).
Task 2: complete (commits a929bf1..b52ef2f, review clean)
Task 3: dispatched (BASE b52ef2f, sonnet)
Task 3: implementer DONE (bb1d12b; full-table run 2155 recipes, 338 unreleased dropped before ForeverDB item names, 21 without learn skill), review dispatched
Task 3: review Approved, spec ✅. ⚠️ checked: author "Sveng" is in the installed addon's TOC; fc_tools/__init__.py exists from Task 1 and deploy ran.
Task 3: minors carried to Task 4 — build.py must convert learn_ranks.json keys to int; duplicate "unreleased" report lines; non-atomic cache write.
Task 3: complete (commits b52ef2f..bb1d12b, review clean)
Task 4: dispatched (BASE bb1d12b, opus — data backbone with a numeric self-check)
Task 4: implementer DONE_WITH_CONCERNS (3f1d808). 2,491 recipes, 0 dropped, 167 without learn skill, self-check 94.4%.
Ruling: zone choice via spf.ZoneCells grid + rectangle fallback accepted — plan's rule failed its own self-check (75%) — wrong zone names on some map pins if the fitted decoding is off; reviewer to examine.
Ruling: add sources[item].vendorPrice from ItemSparse BuyPrice/VendorStackCount — ForeverDB has prices for only 45 NPCs, game table has the standard price — none; pack format extended in context.md. Sent back to implementer before review.
Ruling: lupa attribute collision (.items) — tests use t["items"] — none.
Task 4: fix round 0 (pre-review addition) DONE fea0e5d — 55 passed; 818/897 vendor items have vendorPrice. Review dispatched (opus: large data-logic diff).
Task 4: review (opus) — spec ✅, quality Needs fixes. Important #1: odrop chests and test objects counted as gathering nodes and node zones (wrong "where to gather"; cloth looks gatherable).
Ruling: a gathering node is an odrop object whose name is listed in content/gathering.json; other objects (chests, crates, test objects) are not shown in v1; the build report lists high-chance unlisted objects for hand review — spec's anti-goal is wrong information as fact — new Forever nodes missing from gathering.json show no gather source until added.
Task 4: minor (deferred): ZoneCells column/row offsets are fitted (±1 cell uncertain); needs a code comment.
Task 4: minor (deferred): self-check is in-sample and any-point-matches; 94.4% is not per-spawn accuracy.
Task 4: minor (deferred): build.py ZeroDivisionError when no NPC has both spm and spw.
Task 4: minor (deferred): write_addon rmtree before write; a mid-build failure leaves no data addon.
Task 4: minor (deferred): atomic-write test's fail-midway half would pass on the old code.
Task 4: minor (deferred): items with no name in either source are not listed in build/report.md.
Task 4: minor (deferred): What's Training version hard-coded in build.py.
Task 4: minor (deferred): foreverdb licence fetch skipped if any one licence file is cached.
Task 4: fix round 1/5 (1 addressed, 0 open — gathering nodes limited to listed node names; commits fea0e5d..87ac226)
Task 4: minor (deferred): build_sources defaults node_names to an empty set; a caller omitting it silently gets no nodes.
Task 4: complete (commits bb1d12b..87ac226, review clean after 1 fix round)
Task 5: dispatched (BASE 87ac226, sonnet)
Ruling (found reading the generated fixture before Task 5): vendor price = vendorPrice first, else lowest recorded — recorded prices include reputation discounts — a few copper off if wrong.
Ruling: Path cost with nil costOf charges the dearest priced unit among candidates (or 1); profession page uses prices only when Auctionator is available, else constant 1 — plan's "(costOf or 1)" mixed copper with unit counts and would have broken Task 12's expected path — a different recipe pick in mixed-price cases. Plan, context.md, and briefs 7, 9, 12 amended.
Ruling: Task 7 test uses item 2996 for the "Auctionator errors" case — herbs are vendor-sold in Forever data — none.
Task 5: implementer DONE (BASE 37556fb, 9b22593; 71 passed), review dispatched
Task 5: review Approved, spec ✅. ⚠️ checked: conftest helpers exist from Task 1 and the 71-passed run uses them; fc_nodata sets ns.Data nil, equivalent.
Task 5: minor (deferred): Get caches spell/green on the pack record; stability test cannot tell cache from recompute.
Task 5: minor (deferred): no test for ItemName when an item record has no name; no Footer test with Game absent.
Task 5: minor (deferred): Search scans every item name per query; window should debounce (carry to Task 10).
Task 5: complete (commits 37556fb..9b22593, review clean)
Task 6: dispatched (BASE 9b22593, sonnet)
Task 6: implementer DONE_WITH_CONCERNS (23a535d; 80 passed). Concern is process only: tests and code written together, no RED run captured. Proceeding to review.
Task 6: review Approved, spec ✅. ⚠️ ruled: a vendor source shows vendorPrice, else that vendor's own recorded price (intended; the item-level "lowest recorded" rule is for Prices.Cost). Recipes.Making returns full records (Task 5). No RED run accepted: tests assert real text and choices.
Task 6: minor (deferred): fallback names ("NPC 5", "a profession", "object 1") are invented strings rather than "not recorded yet".
Task 6: minor (deferred): gather text with no zones and with more than three zones is untested; Nearest tie cases untested.
Task 6: complete (commits 9b22593..23a535d, review clean)
Task 7: dispatched (BASE 23a535d, sonnet)
Task 7: implementer DONE (9c7dc5c; 95 passed), review dispatched. Ruling added to context.md: ns.Game stand-ins are userdata in tests; modules check nil, not type.
Task 7: review Approved, spec ✅. ⚠️ noted: Prices checks type()=="function" on the Auctionator function, correct for real addon and Lua-defined stand-ins.
Task 7: minor (deferred): an Auctionator price of 0 is accepted as a price; should require > 0.
Task 7: minor (deferred): Counts accepts NaN/infinity; no test for v1.GetAuctionPriceByItemID being a non-function.
Task 7: complete (commits 23a535d..9c7dc5c, review clean)
Task 8: dispatched (BASE 9c7dc5c, sonnet)
Task 8: implementer DONE (0847e6d; 108 passed), review dispatched. Note for Task 10: Game.Professions filters on ns.Data.professions, so the window must call State.Refresh() right after loading the data addon.
Task 8: review — spec ✅, quality Needs fixes. Important #1: burst test cannot detect a coalescing failure (plan-mandated test). Important #2: handler/refresh errors print to chat on every occurrence, no de-duplication.
Ruling (#1, plan-mandated): strengthen the test to count refresh reads — the plan's test asserts less than its name claims; spec wants one refresh per burst — none.
Ruling (#2): "reported once" means once per distinct event+error text per session — global constraint limits chat output — a repeated error is silent after the first print.
Task 8: minor (deferred): State signature uses table.concat without tostring; copyZone/copyProfessions assume tables.
Task 8: minor (deferred): State.Get returns the live snapshot table.
Task 8: minor (deferred): no tests for Game.Zone through the real API shapes or TrackedQuestTitle.
Task 8: minor (deferred): refresh handler registers before Game's window-open handler (harmless in game with the 0.2s delay); profession window already open at load is not detected until next show.
⚠️ for owner checklist: GetBaseProfessionInfo().professionID and whether GetProfessions lists First Aid/Cooking in the real client.
Task 8: fix round 1/5 (2 addressed, 0 open — burst test counts reads; errors reported once per distinct text; commits 0847e6d..903d0b3)
Task 8: minor (deferred): ReportOnce key includes full error text; errors embedding changing data print once per text.
Task 8: complete (commits 9c7dc5c..903d0b3, review clean after 1 fix round)
Ruling (pre-dispatch Task 9): rank steps come only from Path.Build, gated by an optional max argument; Path.Next inserts nothing — plan text had both Build and Next emitting the rank step at a cap (duplicate) and Build emitting it for already-trained ranks — none.
Task 9: dispatched (BASE 903d0b3, sonnet)
Task 9: implementer DONE (574cb9a; 130 passed), review dispatched.
Task 9: minor (deferred): suggestion title reads "1 materials short" for one material (plan text verbatim); should be "1 material short".
Task 9: review Approved, spec ✅. ⚠️ checked by reviewer against State.lua/Game.lua field names.
Task 9: minor (deferred): Shopping tie-break sorts equal needs by higher item ID; untested branches (lower-spell tie-break, override fall-through, craft-then-trainer mid-walk); no test for pinned recipe with nothing short.
Task 9: complete (commits 903d0b3..574cb9a, review clean)
Ruling (pre-dispatch Task 10): UI code cannot run in the game from here, so Task 10 adds a permissive UI stub (any widget method works) and smoke tests that load every TOC file and drive the window; every later UI task extends them; plus a compile check of every Lua file under Lua 5.1 — catches errors in our own logic, not wrong game API use — some stub upkeep.
Task 10: dispatched (BASE 574cb9a, opus)
OWNER REQUEST (2026-11-26, during Task 10): a panel beside the profession window showing the best recipe to make now, how many, the next recipe, an expandable details block (where to get each material, vendor/Auctionator price), and a Craft button that stops when the recipe is no longer the best. Added as Task 16 (brief written to <workspace>/task-16-brief.md; runs after Task 13, before Task 15).
Ruling: the spec's "nothing opens by itself" rule gains a second owner-requested exception (panel only while a profession window is open; on by default; /fc helper turns it off) — owner asked for it in so many words — none.
Ruling: crafting uses C_TradeSkillUI.CraftRecipe from the button's click (seen in open-licensed Profession Shopping List on this client); no classic DoTradeSkill fallback; enchantments are not batch-crafted — YAGNI until the owner check says otherwise — button hidden if the function is absent.
TODO when no implementer is running: copy Task 16 into the plan file and add the helper section to the spec (docs are in git; avoid sweeping into an implementer's commit).
Docs synced: Task 16 in plan, helper section in spec (owner said "perfect").
Task 10: implementer DONE_WITH_CONCERNS (e641973; 163 passed). Concerns ruled:
Ruling: minimap button visible from login is allowed (spec lists it as a way to open the window); a hide option `/fc minimap` is added in Task 13 — spec over constraint wording — none.
Ruling: favourite control as a text chip accepted for now (font glyph risk); revisit in Task 14 (look).
Ruling: Theme gained layout/texture groups — keeps sizes out of UI files — Task 14 must carry them.
Ruling: search results open pages `recipe`, `profession`, `item`; Task 11 registers a small `item` page (name, where to get it, have, made by, used in) — the plan had no item page but search needs a target and the owner asked "what mat you need and where to get it" — a little extra UI.
Task 10: review dispatched (opus: large untestable-in-game UI diff).
OWNER REQUEST (2026-11-26, during Task 10 review): wiki-style linking: everything clickable; hover a material icon to see where it comes from and bag/bank counts; creature pages (level, location, drop chance); zone pages with directions from where the player is.
Ruling: added as Tasks 17 (data), 18 (links, entity views, directions), 19 (link widgets, hover card, item/npc/zone pages), run before Task 11 so the recipe and profession pages are built with links from the start; briefs 11, 12, 13, 16 amended; new order 17, 18, 19, 11, 12, 13, 16, 15. Cost if wrong: three more task cycles.
Ruling: directions are compass direction plus straight-line distance plus continent, with Show on map; route planning (flight paths, boats) is a separate later project using ForeverDB travel data. Flagged to owner.
Ruling: creature and zone pages cover what the crafting data reaches, not every creature and zone in the game; full coverage means shipping the whole 12 MB database, a later decision. Flagged to owner.
TODO when no implementer is running: copy Tasks 17-19 into the plan and a wiki section into the spec.
Task 10: review (opus): spec OK, quality Needs fixes. Important 1: Button sizes itself from GetStringWidth while its label is anchored to both edges (labels may be cut off in game). Important 2: MinimapButton.lua closely follows Forever Dungeon Routes (MIT) with no credit or licence notice.
Ruling (2): keep the code, add the header credit and ship that addon's MIT licence text in the addon folder, plus a README credit. MIT allows reuse with notice; the spec allows it with credit.
Task 10: minors routed into Task 19's brief (stricter per-type UI stub, List keeps scroll offset and no row wrap, search Enter double-run, Back hidden without history).
Task 10: minor (deferred): ReportOnce can print to chat on a state-triggered page error; Nav history list has no cap; stale-data footer has no smoke test.
Docs synced: Tasks 17-19 and order note in plan, wiki section in spec.
Task 10: fix round 1/5 (2 addressed, 0 open: button sizing from unbounded text width; Forever Dungeon Routes credit and licence; commits e641973..d7a7f72)
Task 10: complete (commits 574cb9a..d7a7f72, review clean after 1 fix round)
Task 17: dispatched (BASE 2ed77da, sonnet)
OWNER DECISIONS (2026-11-26, during Task 17): (1) wants real travel route guidance; (2) "the full database is fine, I have the space on my computer and it can handle processing."
Ruling: full database = Task 20 (build tools only: every item and creature, drops best 10, reverse tables from complete tables, load-time and memory measured with stop limits 5 s / 200 MB), run right after Task 17 while the data code is fresh; pack format unchanged so later tasks are unaffected. Cost if wrong: a slower first open; measured before commit.
Ruling: Search gains creatures and zones with a cached name index (amended into Task 18); item `req` level added. Cost: small.
Ruling: quests stay with Questie (owner's earlier decision); not added to the pack.
Ruling: travel routes are Project 2, planned after this run (needs its own design: flight network, boats, portals, what the character has unlocked; open travel data and a GPL addon exist to learn from). Recorded in the spec's order of work.
New order: 17, 20, 18, 19, 11, 12, 13, 16, 15.
TODO when no implementer is running: copy Task 20 into the plan; update the spec's coverage bullet and order of work.
Docs synced: Task 20 in plan; spec coverage and next-projects section.
Task 17: implementer DONE_WITH_CONCERNS (03359ae; 176 passed). Concerns are observations: one existing exact-dict assertion now ignores the new rect field; short npc rows treated as rank 0. Review dispatched.
Task 17: review spec OK, no Critical or Important findings (approved). Cannot-verify items: generated counts are from the implementer's rebuild; the suite passed there.
Task 17: minor (carried into Task 18's brief): a creature can have only min or only max; one has min above max.
Task 17: minor (deferred): npcTrains keeps one skill line per creature; unnamed items sort as empty names.
Task 17: complete (commits 2ed77da..03359ae, review clean)
Task 20: dispatched (BASE b8d3b8e, sonnet)
Task 20: implementer DONE (23cd29a; 190 passed). Full pack: 26,765 items, 11,075 creatures, 5.66 MB of Lua; load 0.29 s, 34.5 MB, search 20 ms; build 3.4 s. Review dispatched.
Task 20: review: spec gap + quality Needs fixes. Important 1: recipe-referenced items with no name (16 materials, 243 products, 409 references) are now missing from items; undisclosed and untested. Spec gap: on exceeding limits the build still writes data and exits 0.
Ruling (Important 1): an item with no name in either source does not exist for players; a recipe whose product or any material has no name is dropped and reported as unreleased (Task 3's rule, with known items meaning named items); nameless recipe items are removed from recipeItems; real-pack test that every recipe reference is in items. Spec anti-goal: no wrong or empty information. Cost if wrong: about 250 real recipes hidden; they are listed in build/report.md for hand review.
Ruling (deviation): a creature whose only role involves nameless items is left out. Accepted: it would have nothing to list.
Task 20: minor (deferred): test_pack .toc pin loosened to the first three files; one drop-sort assertion no longer exercises unknown-last; generated layout changed for every file (64 KB chunk close).
Task 20: fix round 1/5 (2 addressed + tightening, 0 open: recipes depending on nameless items dropped (2,491 to 2,247); non-zero exit on limit breach; commits 23cd29a..7f01b4a)
Task 20: complete (commits b8d3b8e..7f01b4a, review clean after 1 fix round)
Task 18: dispatched (BASE 7f01b4a, sonnet)
Task 18: implementer DONE (a30028c; 225 passed; real-pack property test covers 65,370 source entries). Review dispatched.
Task 18: review Approved, spec OK. Cannot-verify items: vendor text format and Prices.Cost source flag are from earlier reviewed tasks; shared Percent helper confirmed by the implementer's report and reviewer's Strengths.
Task 18: minors carried into Task 19's brief: pct 0 printed as (0.0%) in Sources text; directions can raise on a nameless map; about 0 yards; untested direction cases.
Task 18: minor (deferred): small helpers duplicated between Links.lua and EntityView.lua; title/haveText built twice in EntityView.
Task 18: complete (commits 7f01b4a..a30028c, review clean)
Task 19: dispatched (BASE a30028c, opus)
Task 19: implementer DONE_WITH_CONCERNS (bf1295b; 257 passed). Concerns are observations: page title only in the window header; shared page code added to UI/List.lua; own wording for no-price/no-source; hover card re-show relies on IsMouseOver; zone header Show-on-map button overlaps text (carry to Task 13). Review dispatched (opus).
Task 19: review (opus): spec OK, quality Needs fixes. Important 1: wheel-scrolling a list while hovering an item leaves the hover card showing the previous item's facts.
Ruling: one page title, in the window header, is enough (brief asked for it in the page header too). Avoids repeating the title. Cost: none.
Ruling: two stub-fidelity minors are load-bearing for the four UI tasks still to come, so they ride with the fix: Hide fires OnHide on visible descendants; script and mouse methods the game has on textures and font strings are allowed by the stub (the test pinning the opposite is removed).
Task 19: minor (deferred): SetMaxWidth(0) means no limit; hover colour lost after reuse until the mouse moves; card stays hidden after some refreshes; two literal +1 pixel values; fillPage refreshes twice on id change; stub Button lacks SetText/GetFontString; stub fires OnSizeChanged only on explicit sizing.
Task 19: fix round 1/5 (1 addressed + 2 stub changes, 0 open: hover card follows the item under the mouse; stub fires OnHide/OnShow on descendants; regions are script regions; commits bf1295b..096ef2f)
Task 19: complete (commits a30028c..096ef2f, review clean after 1 fix round)
Ruling (pre-dispatch Task 11): the crafting page's 'search text' filter is a small filter box on that page (throttled like the window search) plus profession chips (All, the character's professions first). Plan text was ambiguous about which search text. Cost: none.
Task 11: dispatched (BASE 096ef2f, sonnet)
Task 11: implementer DONE_WITH_CONCERNS (0d13950; 282 passed). Concerns are observations: chip area fixed at two rows; own wording for empty states and the cost line; a material row kind added to UI/List.lua. Review dispatched.
Task 11: review: spec gap + Needs fixes. Important: profession names plain text on the recipe sub line and every all-recipes row; the 'Taught by <item>' learn line is plain text (owner's wiki-linking rule not fully met).
Ruling: both are fixed as the reviewer says; an always-true assertion in the smoke tests is removed in the same round (a test that asserts nothing).
Task 11: minor (deferred): duplicate UI.SEARCH_DELAY line; long enchantment name can run under the Pin button; a non-enchant recipe with no product says 'makes 1'; chip area fixed at two rows (owner check).
Task 11: fix round 1/5 (2 Important addressed, 1 open: the never-failing assertion is still in tests/test_ui_smoke.py although the fix report says it was removed; commits 0d13950..7034f00)
Task 11: fix round 2/5 (1 addressed, 0 open: the never-failing assertion replaced with a real one; commits 7034f00..11e14ba)
Task 11: minor (deferred): two assert all(...) checks in tests/test_pack.py pass vacuously on an empty collection; sub-line smoke assertions check split pieces.
Task 11: complete (commits 096ef2f..11e14ba, review clean after 2 fix rounds)
Task 12: dispatched (BASE 11e14ba, sonnet)
Task 12: implementer DONE (3135847; 316 passed). Choices noted: gathering professions show nodes and no steps; Trainers toggles; gather colour not drawn; unregistered-page test now uses 'nowhere'. Review dispatched.
Task 12: review Approved, spec OK. Cannot-verify items: Path.Build's nil-cost rule was reviewed and tested in Task 9; unknown-skill-line header clearing carried into Task 13's brief.
Ruling: gathering professions show the node list, not the handful of camp recipes as levelling steps. Owner asked where to gather; the camp recipes appear on the crafting page. Cost: none.
Task 12: minor (deferred): price changes do not invalidate the cached path until skill/cap/known change; trainers and unknown-learn count computed on every Build; gather colour not drawn; toggles call State.Known again; test gaps (trainer order, hidden-button count, price-mode step text).
Task 12: minors carried into Task 13's brief: unknown skill line header; Fishing label.
Task 12: complete (commits 11e14ba..3135847, review clean)
Task 13: dispatched (BASE 3135847, opus: map and waypoint game API)
Task 13: implementer DONE_WITH_CONCERNS (ce2cce6; 350 passed). Concerns are in-game unknowns (map in combat; TomTom-only pin; silent when a map refuses a waypoint) and one reading (the strip's need entry splits into recipe link, item button, source links). Review dispatched (opus).
Task 13: review (opus): spec OK, quality Needs fixes. Important 1: the map is opened with the global OpenWorldMap only; two working Forever addons prefer C_Map.OpenWorldMap to avoid a 'blocked action' blamed on the addon.
Ruling: prefer C_Map.OpenWorldMap, fall back to the global. The plan named the global, but the plan's goal is correct API use on this client. Cost: none.
Ruling (behaviour, same function, decided now rather than deferred): a map that refuses a pin prints the could-not-place sentence; a TomTom failure falls back to the game's own pin; TomTom waypoints are passed crazy=true (arrow follows), persistent=false (do not pile up across sessions), silent=true (no TomTom chat line). Player-facing behaviour of Show on map. Cost: small.
Task 13: minor (deferred): a failed super-track call reported as no pin although the pin is set; 50 px left blank above the data-missing message; a suggestion chip that does not fit is hidden whole; ellipsis on cut strip text unverified (owner checklist).
Task 13: fix round 1/5 (1 addressed + 3 rulings, 0 open: C_Map.OpenWorldMap preferred; refused map says so; TomTom failure falls back; TomTom options; commits ce2cce6..10ab5a7)
Task 13: complete (commits 3135847..10ab5a7, review clean after 1 fix round)
Ruling (pre-dispatch Task 16): helper reuses ProfessionView's cached path; shared data loader; StopCraft confirmed or a no-op. Crafting fires bag updates constantly; recomputing a 300-point path each time would stutter. Cost: none.
Task 16: dispatched (BASE 10ab5a7, opus: crafting game API)
Task 16: implementer DONE_WITH_CONCERNS (f4f0a0e; 395 passed). Key concern: a function to stop a repeating craft could not be confirmed to exist, so Craft <n> would make all n even after the recipe stops being useful.
Ruling: the batch is capped so stopping is never needed: craftCount = min(canMake, step.to - current skill). Each craft gives at most one skill point, so that many crafts can never pass the point where the recipe stops being the best; the player presses Craft again for the remainder. The owner asked for crafting only until it is no longer useful; this guarantees it without an unconfirmed game function. Cost: an extra click while a recipe is yellow. Sent back before review.
Ruling: enchantments get no Craft button (implementer's choice) accepted; redraw on BAG_UPDATE_DELAYED while shown accepted (bag counts are not a state change).
Task 16: pre-review change DONE (1f0ebba; 398 passed): safe craft batch. Review dispatched (opus).
Task 16: review (opus): spec OK, quality Needs fixes. Important 1: switching profession while the window stays open can leave the panel on the wrong profession and its Craft button would send that profession's recipe. Important 2: for gathering professions (Mining's smelting window) the panel says 'visit a trainer' wherever no smelting recipe gives skill, which is false for a skill raised from nodes.
Ruling (1): refresh on TRADE_SKILL_LIST_UPDATE; the click checks the open profession and recomputes the batch from the live skill before crafting.
Ruling (2): for a gathering profession the helper shows a craft step when one gives skill; where the path would say visit a trainer it says to gather instead and links to the profession page. Smelting is real crafting; hiding the panel would lose it. Cost: none.
Ruling (minors decided now, all on the panel): the profession name in the title is a link; frame strata MEDIUM like the game's panels.
Task 16: minor (deferred): ReportOnce can print outside a /fc reply on an error; small helper duplicated between HelperView and ProfessionView; the report's reading of an API documentation flag.
Task 16: fix round 1/5 (2 addressed + 2 rulings, 0 open: follows profession switches, click guards on open profession and live skill, gathering advice, title link, MEDIUM strata; commits 1f0ebba..1be1bcb)
Task 16: minor (deferred): a click swallowed when the mismatch refresh finds an unchanged signature.
Task 16: complete (commits 10ab5a7..1be1bcb, review clean after 1 fix round)
Task 15: dispatched (BASE 1be1bcb, sonnet)
Task 15: implementer DONE (8c09a32; 410 passed; docs only). Review dispatched.
Task 15: review: Approved with one Important: README says the default build also writes the test fixture; it does not (the fixture needs --fixture and --spells).
Ruling: fix the README sentence; also (owner-facing, decided now) say how the owner reports back, and mark the two checks a player cannot set up on demand (a map that refuses pins; a long subzone name) as optional with skip wording.
Task 15: fix round 1/5 (1 addressed + 3 checklist changes, 0 open; commits 8c09a32..bb34b39)
Task 15: minor (deferred): README says the measure command checks 'size' and the build exits over 'size limits'; it measures load time and memory.
Task 15: complete (commits 1be1bcb..bb34b39, review clean after 1 fix round)
ALL TASKS COMPLETE (1-13, 15-20; Task 14 look deferred by owner). Final whole-branch review next.
FINAL REVIEW (fable, base 4c72b06, head bb34b39): With fixes. Critical 1: levelling path and helper recommend recipes the character does not know (plan's own learnable rule). Important 2-7: known-recipe game function may be missing; open window does not update on bag change or recipe learned; vendors/trainers not filtered by faction; skinning rule wrong below 100; 'how you learn it' names no place and links nothing; professions read only from GetProfessions slots. Plus small ones. Deferred minors triaged: none must be fixed before handover beyond those folded into the fix wave.
Ruling (Critical 1): a recipe is a path candidate when known, or unknown with learn at or below the skill and learned with the profession or from a trainer; drop, vendor, quest, and unrecorded recipes only when known; unknown steps are marked and say 'learn it first' with where; the helper has no Craft button for them. The plan's rule let any recipe with a low enough learn skill onto the path. Cost if wrong: a cheaper vendor-bought recipe the player could buy is not suggested.
Ruling (2): KnowsSpell tries C_SpellBook.IsSpellKnown, then IsPlayerSpell, then IsSpellKnown. Cost: none.
Ruling (3): the main window refreshes on bag updates and recipe learned while shown, coalesced. Cost: a little redraw work while the window is open.
Ruling (4): creatures get a side from ForeverDB; sources and trainers skip the other faction's; data rebuilt now, not left as a known limitation. Cost if the side data is wrong: a usable vendor hidden.
Ruling (5): skinning level is 10 + floor(skill/10) below 100, floor(skill/5) from 100, still labelled from Classic.
Ruling (6): the learn line links the recipe item and names the nearest trainer with a map button.
Ruling (7): Professions also asks C_SkillInfo.GetSkillLineInfoByID for each pack profession not already found.
Ruling (small ones): all fixed in the same wave; dead code Path.Next, UI.Helper.Show, Widgets.Link removed if unused; duplicated name helpers left alone; a /fc helper reset command added; GPL text shipped in the addon folder.
Final fix wave: dispatched (FIX_BASE bb34b39, opus), brief at <workspace>/final-fix-brief.md
Final fix wave: implementer DONE (commits bb34b39..bd13bdc; 476 passed; data rebuilt, 3,841 creatures with a side). Scoped re-review dispatched (opus).
Final fix wave: re-review (opus): all findings addressed (Critical 1, Important 2-7, small 1-15, fixture, checklist), confirmed on the real pack (24,823 path steps, 1,632 vendor picks); no new Critical or Important breakage. Ready to hand to the owner.
Final: minor (deferred): the search results page re-runs the search on every bag-update burst while open (3-11 ms); KnowsSpell costs up to three game calls per unknown recipe on each profession page build; a skill-line table with rank 0 and a positive cap counts as learned.
RUN COMPLETE: Tasks 1-13, 15-20 and the final fix wave. Head bd13bdc. 476 tests pass. Task 14 (look) deferred by the owner.
```

## Commit ids changed on 2026-11-28

Before the first upload to GitHub the author name on every commit was replaced with the GitHub handle, which gives each commit a new id. File contents are unchanged. Ids quoted above are the old ones; this table maps them.

| Old id | New id | Commit |
|---|---|---|
| 4c72b06 | 735f5b6 | docs: design and build plan for Forever Compendium |
| a929bf1 | 27f4357 | chore: repository, Lua test harness, loadable addon |
| b52ef2f | f6e8e50 | feat: default theme tokens |
| bb1d12b | 607f3bb | feat: build recipe records from game tables |
| 3f1d808 | c33d600 | feat: data addon built from game tables and ForeverDB |
| fea0e5d | ee27a3c | feat: vendor price from the game's ItemSparse table |
| 87ac226 | 52c1591 | fix: only listed gathering nodes count as nodes and zones |
| 37556fb | 2da52ff | docs: amend plan for vendor prices and levelling cost rule |
| 9b22593 | 8a65526 | feat: recipe lookups, difficulty colours, search |
| 23a535d | 8cd6c52 | feat: where-to-get-it sources with nearest place |
| 9c7dc5c | 9af496f | feat: material counts and optional Auctionator prices |
| 0847e6d | 41a5b03 | feat: character state from guarded game reads |
| 903d0b3 | beea80f | fix: coalescing test counts reads; report errors once per session |
| 574cb9a | 08268d5 | feat: levelling path, suggestions, strip contents |
| e641973 | 85d8e4d | feat: window shell, navigation, search, link box, minimap button |
| 1a94a82 | a8646f1 | docs: add the profession window helper to the design and plan |
| d7a7f72 | 0a58a3b | fix: buttons sized from full text width; credit Forever Dungeon Routes for the minimap button |
| 2ed77da | 180dad9 | docs: add wiki-style linking tasks to the design and plan |
| 03359ae | 7e5703f | feat: creature and zone data for linked pages |
| b8d3b8e | 90a8989 | docs: full database coverage task; travel routes queued as the next project |
| 23cd29a | 0ed7826 | feat: full database coverage for items and creatures |
| 7f01b4a | 14ad45b | fix: drop recipes that depend on nameless items; non-zero exit when a limit is exceeded |
| a30028c | 5475f59 | feat: links, item, creature and zone views, directions |
| bf1295b | 4ece888 | feat: linked item, creature and zone pages with hover cards |
| 096ef2f | 1cf44d3 | fix: hover card follows the item when a list scrolls under the mouse |
| 0d13950 | 0b78a22 | feat: recipe page and crafting front page |
| 7034f00 | 6a30d3d | fix: profession and taught-by item are links on the recipe page and crafting rows |
| 11e14ba | f0bd9fc | test: replace a crafting assertion that could not fail |
| 3135847 | b4a3c3b | feat: profession page with next steps and gathering |
| ce2cce6 | 758ac53 | feat: You are here strip, suggested row, show on map |
| 10ab5a7 | 1da7a38 | fix: open the map through C_Map, fall back from TomTom, quiet non-persistent TomTom waypoints |
| f4f0a0e | 67ef21c | feat: profession window helper with craft button |
| 1f0ebba | 2ab73c1 | fix: helper crafts in batches that never pass the recipe's useful range |
| 1be1bcb | aa6e045 | fix: helper follows profession switches, guards the craft click, advises gatherers |
| 8c09a32 | 0879dc2 | docs: acceptance checklist and README |
| bb34b39 | ede1cbc | docs: correct build commands in README; make optional checks actionable |
| 9ccbbde | 466431d | build: record the side a one-faction creature serves; learn-rule fixture |
| eac41a7 | fcee4cd | fix: levelling path names only known or trainable recipes; faction, known-recipe and profession reads |
| ba5e3f9 | 9c89f61 | fix: final review small findings; rebuilt data with creature sides; docs |
| bd13bdc | 5b6ff16 | test: the real-pack faction check needs creatures with a side |
| d5f535a | 615b9ba | docs: keep the build ledger with its rulings |
