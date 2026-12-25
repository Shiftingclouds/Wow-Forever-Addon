# What is left to do

Gathered on 2026-12-24 from the plans, the notes and the code. In the order suggested for doing them.
Details stay where they are; this list points to them.

## 1. Next: a minimize button on the profession pop-up

Asked for by the owner on 2026-12-24. Not started. (`ForeverCompendium/UI/ProfessionHelper.lua`)

- [ ] A minimize button beside the round button with the cross.
- [ ] The pop-up **starts minimized** and opens up only when the player clicks it.
- [ ] Update the tests, `README.md` and the pop-up part of `docs/checklists/project-1-acceptance.md`, which expect it to open in full.

The builder's calls, for the owner to overrule:

- Minimized, it is a slim bar: the profession's picture, its name and the skill bar. A click on the button opens it.
- It starts minimized every time a profession window opens, also when it was open the last time.
- The cross still hides it until the next time a profession window opens.
- When opened near the bottom of the screen it moves up to fit, as the full pop-up does now.

## 2. Keep the work safe

- [x] Save the finished work (the repairs, the Night Sky theme and the pop-ups) to the project's history. Done 2026-12-24.
- [ ] Upload to GitHub, when the owner says so. Everything since 2026-12-02 is missing there.

## 3. Look at it in the game (only the owner can)

The list is `docs/checklists/project-1-acceptance.md`; nothing on it is ticked yet. What the next steps wait for:

- [x] Night Sky on the pop-up beside the profession window: the owner says it works in the game (2026-12-24).
- [ ] The pop-up beside the profession window, and its `Craft` button.
- [ ] Dungeons: do the map pictures show, and does the dot for the player show?

## 4. The Suggested page in the Night Sky look

Chosen on 2026-12-21. The theme, the shared pieces and the pop-ups are built, the page is not. Steps: `DESIGN_PLAN.md`, 2 and 4 to 9.

- [ ] The window: larger, star-filled title, star-field menu bars, colourful bottom strip.
- [ ] The page: top card with the painting, profession cards, picture tiles for Favourites and Recent.
- [ ] In a dungeon: the map on top, the sections below fold up and open again.
- [ ] The data source line moves to Settings; `CREATIVE_DIRECTION.md` gets the new rules.
- [ ] Later: the other pages. They have the new colours but still the older layout.

## 5. "Can I farm this at my level?"

Asked for by the owner on 2026-12-02. Only partly there: `Farms & gold` has a `My level & skills` filter.

- [ ] Item pages: say for each place whether it is feasible at the character's level.
- [ ] Profession pages: sort materials into easy, with effort, and near impossible without a group.

## 6. Smaller things

- [ ] "I'm lost": bright routes for more dungeons. Three have them: Ruins of Lordaeron, Shadowfang Keep and Deadmines.
- [ ] Blacksmithing above about 239: the advice has only rare-weapon recipes to offer (noted 2026-11-29; check whether the newer data fixed it).

## Not doing

- Craft requests from chat: the owner has another addon for that (2026-12-24).
- The Codex copy of the project is no longer used (2026-12-24). `D:\WoW Addon` is the only one.
