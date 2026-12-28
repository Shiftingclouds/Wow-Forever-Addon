# What is left to do

Gathered on 2026-12-24 from the plans, the notes and the code. In the order suggested for doing them.
Details stay where they are; this list points to them.

## 1. A minimize button on the profession pop-up

Asked for by the owner and built on 2026-12-24.

- [x] It starts as a tiny square with the profession's picture, on the upper right corner of the profession window. A click opens it, the minus folds it again. (The slim bar built first was "still way too large".)
- [x] It is a square again each time a profession window opens. It stays open while that window does.
- [x] The owner looked at it in the game (2026-12-28): it opens and folds.
- [x] The cross made the square vanish until the profession window was opened again. Since 2026-12-28 it leaves the square.
- [ ] The owner sees that in the game.

## 2. Keep the work safe

- [x] Save the finished work (the repairs, the Night Sky theme and the pop-ups) to the project's history. Done 2026-12-24.
- [x] Upload to GitHub: everything up to 2026-12-24 went up on 2026-12-28, with the owner's yes.

## 3. Look at it in the game (only the owner can)

The list is `docs/checklists/project-1-acceptance.md`; nothing on it is ticked yet. What the next steps wait for:

- [x] Night Sky on the pop-up beside the profession window: the owner says it works in the game (2026-12-24).
- [ ] The pop-up beside the profession window, and its `Craft` button.
- [ ] Dungeons: do the map pictures show, and does the dot for the player show?

## 4. The whole app in the Night Sky look

Built on 2026-12-24: the window, Suggested, the dungeon map card and every other page.

- [x] The window: larger, star-filled title, star-field menu bars, colourful bottom strip.
- [x] Suggested: top card with the painting, profession cards, picture tiles for Favourites and Recent.
- [x] In a dungeon: the map on top, the sections below fold up and open again.
- [x] The other pages: the new letters, a sky behind each summary, icons that glow, the violet main button.
- [x] The data source line is at the foot of Settings; the records have the new rules.
- [ ] The owner looks at it in the game.

## 5. "Can I farm this at my level?"

Asked for by the owner on 2026-12-02. `Farms & gold` also has a `My level & skills` filter.

Built on 2026-12-24 (`Core/Reach.lua`). An ordinary creature up to your level is easy, up to 3 levels above takes effort; an elite has to be 10 (easy) or 5 (effort) levels below you, a boss 10 more. Veins, herbs and hides also need the skill.

- [x] Item pages: say for each place whether it is feasible at the character's level.
- [x] Profession pages: sort materials into easy, with effort, and near impossible without a group.
- [ ] The owner says whether the limits feel right in the game.

## 6. Smaller things

- [x] "I'm lost": bright routes for more dungeons. Since 2026-12-24 in 30 of 35: wherever the recorded route is one unbroken line (`Landmarks.Certain`). Without: Alcaz Prison, Blackmaw Hold, Dire Maul West, Lower Blackrock Spire and Scholomance, whose routes come back to a floor in an order nobody has checked.
- [x] Blacksmithing above about 239: checked 2026-12-24 with the newer data. The path goes on to 242, and there and at 260 it names the plans to buy and who sells them (Magnus Frostwake, Western Plaguelands).

## 7. Asked for on 2026-12-24, after the first look at the new pages

- [x] Really thin outlines of moving rainbow light everywhere; buttons that look raised and glow; shadows under the windows.
- [x] `Farms & gold`: `Closest to me` and `Most money now`.
- [x] "easy" and "not alone" where they can be seen: on every row of `Farms & gold`, on the card that appears when you point at an item, and in colour on item pages. They were missing in the game because it had not been restarted since the new file was installed.
- [x] A new safe copy of everything: `D:\WoW Addon Backup\2026-12-24`.
- [ ] The owner restarts the game and looks at all of it.

## 8. The addon updates itself

Asked for on 2026-12-28. Built the same day (`updater/`), tried with the real GitHub on a scratch folder.

- [x] A helper on the PC looks on GitHub while the game runs, installs a higher version and shows a message to type `/reload` (the owner's second wish). A version with new files or pictures waits until the game is closed.
- [x] The version (now 0.2.0) at the foot of Settings; a check that it goes up with every upload (`fc_tools.release`).
- [ ] The owner double-clicks `updater\Turn On Auto Update.cmd`.
- [ ] Upload version 0.2.0, when the owner says so (2026-12-28: "lets hold off", not important).
- [ ] Not built: the data (drops, prices of vendors, new recipes) following a game update by itself. It is rebuilt by hand; the data is from build 71542, the game was at 71619 on 2026-12-28.

## 9. The map in front

- [x] `Show on map` puts the map in front: the Compendium and the profession pop-up step behind it, and come back when the map closes, with a click on them, or with `/fc` (2026-12-28).
- [ ] The owner sees that in the game.

## 10. The best gold farms every day

Asked for on 2026-12-28: "daily checks on best gold farms to stay ahead of the herd". Built the same day.

- [x] Prices from TradeSkillMaster (its desktop app fetches them hourly), so no scan is needed.
- [x] `Rising prices`; `/fc today`; how the price stands and how well it sells on every row.
- [x] Farms of the day: a tip in chat once a day.
- [ ] The owner looks at it in the game.
- [x] New drops and farm spots (ForeverDB) by themselves: every week, or every day (`tools\Farm Data Every Week.cmd`, `... Every Day.cmd`). On since 2026-12-28, weekly.

## 11. Leveling alts

Asked for on 2026-12-28: "a tab that shows fastest leveling through questing, which ones to skip that waste time, which ones offer the best xp and gear that you dont wanna miss", and what other addons for this have. Built the same day.

- [x] `Leveling` in the menu, `/fc level`: Route, Don't miss, Skip, Dungeon quests, My characters.
- [x] From other addons: a guide that pins the next step, XP an hour and time to level, XP waiting in the log, rested XP of every character, a hint when a quest giver offers a quest.
- [ ] The owner restarts the game and looks at it: does the route make sense, do the skips?
- Left to other addons: accepting quests by itself (Questie, DialogueUI), reminders to train (WhatsTraining).

## 12. Filters that show whether they are on

- [x] A button that is on is filled bright with dark letters, on every page and in every theme; before it had only a thin edge (asked for on 2026-12-28 about `Farms & gold`).
- [ ] The owner sees that in the game.

## 13. Town checklist and learning from own play

Chosen by the owner on 2026-12-28 from the ideas offered ("yeah i like both ideas"). Built the same day.

- [x] Town checklist: a card on entering a town, `/fc town` (`Core/Town.lua`, `UI/TownCard.lua`).
- [x] Learning: quest times, drops, gold an hour by zone (`Core/Learn.lua`), used by Leveling and Farms & gold.
- [x] Quests to hand in are off the card unless switched on: the map shows them (owner, 2026-12-28).
- [ ] The owner restarts the game and sees both: does the card come at the right moment, is it too much?

## 14. Settings for everything

Asked for on 2026-12-28: "an option to turn off and on anything and any function, and to tweak and adjust things like size, appearance, text, and app behaviur".

- [x] Six tabs: Look, Text, Features, Town, Menu, Behaviour (`Core/Options.lua`, `UI/Pages/Settings.lua`).
- [ ] The owner sees that in the game.

## 15. Every addon's answer in one spot

Asked for on 2026-12-28: "i have so many addons like mastercraft or BiS that already do some of this stuff and may conflict or override, but if you could compile all that data into one spot that would be great".

- [x] Advice for every item: wear, keep, send, auction or vendor (`Core/Verdict.lua`), on the card, the item page and the game's tooltips.
- [x] Asked live, through their public functions: TradeSkillMaster, Auctionator, Leveling BiS, Pawn, Syndicator, TomTom. Each can be left out (Settings > Addons).
- [x] Mastercraft is not read (all rights reserved); the Addons tab only says where it does the same job.
- [ ] The owner sees it in the game. Other characters have to log in once before things are sent to them.
- Could follow: Shortest Path Forever (it offers functions for the fastest way).

## 16. In place of Mastercraft

Asked for on 2026-12-28: "can you see what mastercraft does that we are missing so that i can just remove mastercraft without losing any benefits", then all five groups. Compared with its public page only; its code was not read.

- [x] Herbs and veins on the world map and the minimap (`Core/Nodes.lua`, `UI/NodePins.lua`, about 28,000 places in the pack's `Nodes.lua`), own finds remembered.
- [x] Cooldowns of all characters, with a notice (`Core/Cooldowns.lua`).
- [x] Fishing bar and log (`Core/Fishing.lua`, `UI/FishBar.lua`).
- [x] Who can make it, mail to other characters (`Core/Crafters.lua`, `UI/SideCards.lua`).
- [x] Trainer and bank cards, tracking reminder, missing tools, what was paid, disenchanting, collecting.
- [x] The Tracker page and two more tabs in Settings.
- [ ] The owner restarts the game and tries it, with Mastercraft turned off but not deleted. Most uncertain without the game: the minimap positions, the fishing button, taking from the bank, filling in the letter, the look of the pins on OpenMap's map.
- Left out: its trade board, crafters online and orders between players (they need others with the same addon), controller support, other languages, its Camping and Waylaid Supplies pages.

## 17. In place of Exquisite's bars and NightVend

Asked for on 2026-12-28: "could you take over the spell bar asthetic and auto sell functions that I have the addon Exquisite for?" Both addons are all rights reserved: their code and pictures were not opened. Ours is drawn and written from scratch.

- [x] The game's action buttons in five shapes with the moving edge (`UI/BarSkin.lua`, pictures from `tools/fc_tools/bars.py`).
- [x] Selling grey junk and an own list, a card with offers, repair (`Core/Selling.lua`, `UI/SideCards.lua`).
- [x] A tab Bars & selling in Settings, a tab Selling on the Tracker page.
- [ ] The owner restarts the game and looks. Most uncertain without the game: whether every part of a button takes the shape (the glow of a proc and of Glowing Bars stays square), and keys and counts outside the corners of a diamond.
- Left out: Exquisite's Smart Bar itself (food, conjuring, mana gem), cast bar, pets, outfits, drop toasts; NightVend's destroying of items and its vendor window.

## 18. Nebula cast bar

Asked for on 2026-12-28: "i want a shooting star nebula purple rainbow vibe for my spell casting timer bar".

- [x] Own bar in place of the game's (`UI/CastBar.lua`, pictures from `tools/fc_tools/castbar.py`), a tab in Settings, `/fc cast` to move it.
- [ ] The owner sees it in the game. Most uncertain without the game: that the pictures are cut off exactly at the end of the fill, and how it does in a dungeon fight, where the game keeps the times secret.

- [x] 2026-12-28, after "there should be an animation of like a comet or several shooting stars that actually move and have shape", "a little bigger, wider", "a rectangle shape": a burning comet, stars that chase it, 400 by 32, a rectangle.
- [x] The experience bar as a rainbow (`UI/XpBar.lua`), and a button for the town checklist at the top of Suggested.
- [x] "an assortment of cute glowing effects with the mouse cursor, with lots of different options": 18 kinds (`UI/CursorFx.lua`, pictures from `tools/fc_tools/cursor.py`), a tab Mouse in Settings.
- [x] The same day, in the game: "the light of the xp bar works great", "the mouse glow is definitely too much, the flicker is annoying and the stream isn't consistent", "thinner and more ribbon like": the puffs are one thin unbroken line now. The town button stood behind the painting on Suggested; it is beside the title now.
- Not in the game yet when the owner wrote that: the last start was before the cast bar was installed.
- [x] "Not in a fight" is a switch of its own; the light under the mouse has shapes, colours and a tab of its own.
- [x] "can you change the colors of the buttons for character and stuff and the bag symbols? and the mini map?": `UI/Hud.lua`, pictures from `tools/fc_tools/hud.py`, after Blizzard's own interface code for this game.
- [x] "maybe having both options, presets and sliders is better": a slider beside the buttons of every size, brightness and strength (`Widgets.Slider`).
- [x] "also dont know if you can change the chat box look too": `UI/ChatLook.lua`, a tab Chat.
- [x] "for the arcane, there should be a separate option to turn off the arcane symbol or change its size": a switch, a size and a strength of its own on the tab Mouse light.
- [x] The same day: buffs, tooltips, the quest list (Questie's or the game's own) and Baganator's bag window in our look (`UI/FrameLook.lua`), a tab for each. Debuffs keep the game's edge: its colour tells what removes them.
- [x] "Before you leave is broken, it has icons and borders but its black inside": words written before the game had loaded our font file stayed blank. `Widgets.Font` writes them again. Inferred and reproduced in a test (`tests/test_font_loading.py`), not seen in the game.
- [x] "you made all of the mouse effects ribbons ... styles should be distinct. I just want them to flow without stutter": each kind has its own material again (curtains, mist, flames, smoke, a comet, a galaxy, petals); only Rainbow, Arcane and Storm are lines. `tests/test_cursor_fx.py` looks at every kind for a gap or a blink.
- [x] "the mouse and mouse light settings should all be under the same tab": one tab, Mouse.
- [x] "when you turn off shaped buttons it just locks whatever option you had into place": what the game had is remembered and put back at once (`UI/BarSkin.lua`), also for the stance buttons, the bags and the addon buttons round the minimap, which had the same fault.
- [x] "would like more options for the XP bar": a tab of its own, ten looks (`tools/fc_tools/xpbar.py`), speed, star, dust, rested part, words.
- [ ] The owner restarts the game and looks at all of it.

## 19. A window of any shape

Asked for on 2026-12-28: "I can change the size but it limits me, it doesnt reform the text or shorten the sides or anything in order to fit inside whatever shape I make".

- [x] Every page reflows from 480 by 360 up (`UI/Fit.lua`): rows of buttons wrap, cards stack, texts wrap, what is too long scrolls, the menu folds to pictures. `tests/test_fit.py` opens the pages in five shapes.
- [x] A mistake found on the way: half of the tabs in Settings stood beyond the right edge of the window. They wrap now, and a test looks at it.
- [ ] The owner drags it in the game. Most uncertain without the game: how smooth it is while dragging.

## 20. Suggested, the bank tips and the red buttons

Asked for on 2026-12-28.

- [x] Suggested begins with the page that was open last and what belongs to it (`Core/Related.lua`). The farming card of the zone went to the top of Farms & gold.
- [x] The bank tips are a rainbow square left of the bag slots; a click opens and closes the card, and it stays as it was left. With Baganator the card stood behind the window, because the game's own bank window is never seen then. It finds free room in front now, and so do the mail, trainer and vendor cards.
- [x] The game's red and gold buttons, and the red crosses, in our look (`UI/ButtonLook.lua`).
- [x] The ring round the minimap goes by one setting (two of them coloured the same ring), and the rings of all icons are found by their picture, whichever addon made the button.
- [x] The title at the top of the window: thin rainbow edges, and a nebula with falling stars in the letters. It can be stilled in Settings, Look.
- [x] The words on the experience bar fit it, with a dark outline and a shade behind them.
- [x] Chat: tabs in our look that stay visible, storybook letters. The tabs of the bank (Baganator) go with the bag window.
- [x] Freeze watch (`/fc lag`): which addon is busy when the game stops. Changing the bar page freezes it for 3 to 5 seconds; the cause is not known yet.
- [ ] Read `lag` in the saved variables after the owner has changed the bar page, and act on it.
- [x] Own frame, target and the others in the rainbow look; ten looks and three effects for health and mana bars.
- [ ] The owner looks at all of it in the game. Most uncertain: whether every red button is found, and whether any window of another addon looks odd with them.

## Not doing

- Craft requests from chat: the owner has another addon for that (2026-12-24).
- The Codex copy of the project is no longer used (2026-12-24). `D:\WoW Addon` is the only one.
