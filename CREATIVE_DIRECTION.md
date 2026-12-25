# Forever Compendium

**Keep my place.** If I leave a profession window to buy thread, follow a friend into a dungeon and come back tomorrow, the Compendium should remember what I was making and tell me what I still need.

The reference book stays searchable. Its front page earns its place by answering the question that brought the player back. A person playing with friends should be able to glance at the answer while the group keeps moving.

## One goal at a time

**The player chooses the goal.** A pin is deliberate. Opening a component, checking a vendor or following a link leaves the goal intact. Only a new pin or an explicit unpin replaces it. Favourites are for things worth keeping around.

**Show the useful number.** Four crafts can produce eight items. “2 short” belongs beside the material it describes. Count what is in bags, name what is in storage and price only the shortage when suggesting a purchase. The recipe page still gives the cost of the whole batch.

**Keep the next action in one place.** The upper part of the card holds the recipe and progress. The lower part can change as the player moves. A destination gets a map button when coordinates exist. A component opens its recipe. When supplies are ready, keep the card and say whether the recipe still needs to be learned.

## Make the route worth repeating

A pinned craft can become a reason to leave town. Follow the missing material to **Farm sites**, pin a recorded point and start a run when you arrive. When a friend needs help, finish the timer. The next evening, **My runs** can put a pin where you started and value the same haul at today's available auction prices.

Keep three kinds of evidence distinct. The map shows possible locations. Player reports describe loot from a type of source over four weeks. A personal run measures the change in one player's bags. Each number should say what it measures. A projected hourly value needs a timed run and a fresh quote. Never turn a map point count into a gold forecast.

## The visual language

A night sky: star fields behind the cards, storybook letters for names and headings, calm round ones for the rest. Rainbow edges run around the one thing that matters now and around what is pointed at; everything else stays still. The rules are in `DESIGN_MEMORY.md`. The recipe name is the largest text on the card. Use the game's item icon to help the eye find it again. Pale violet is for links and progress, rose for shortages, gold stars and green for readiness. Every colour has a number or a sentence alongside it. Use a single raised button for the immediate action: violet, or the theme's own colour.

![Three states of one pinned recipe](design/mockups/PinnedCrafting.png)

These are three moments in one card. The example uses the addon's recipe and vendor records with simulated inventory in Hillsbrad Foothills. The icons and native button are stand-ins. The live client supplies both.

## Black glass and the local guide

Keep the opening screen useful before anyone pins a recipe. Lead with the player's zone and a few materials they can inspect. One click opens nearby sites. In a supported dungeon, offer the map and recovery guide in the same space. A pinned batch keeps priority in both places.

The winged sapphire on the book clasp ties the illustrations together. The compass stands for Suggested and the coin pouch for Farms & gold. The little scroll distinguishes a recipe from the chest used for the item it produces. Keep each painted silhouette recognizable at menu size. Reserve large illustrations for the open book and the [profession cards](design/mockups/Professions.png).

The current section has a vertical marker. Tabs use an underline. Keep these cues and all names visible in both art modes. High Contrast uses the simpler line drawings and the theme's colours. The artwork toggle restores those drawings in the other themes too.

The [source sheets](design/paintings) contain 16 navigation and category symbols, 12 profession tools and two illustrated books. To export the game textures on Windows, run `./tools/export-paintings.ps1`. Add `-Png` to export separate transparent PNGs into `build/Artwork`. Each texture keeps its aspect ratio and transparent margins. The addon only loads the packaged TGAs. The closed book is also the addon's icon in the client.

These [opening screen](design/mockups/FieldGuide.png), [farm browser](design/mockups/FarmBrowser.png) and [search](design/mockups/CompendiumSearch.png) previews use the addon's frame positions, packaged fonts and data, and a simulated level 14 character in Tirisfal Glades. Native controls, line wrapping and item icons can differ in the game.

## Find your way back

**I'm lost** starts with something the player can recognize. A landmark is a starting point, a boss kill comes from the game, and a checklist tick belongs to the player. Preserve all three independently. A route can take a player through a floor with no boss, or through the same courtyard twice. Keep each pass in its recorded order. Show the bright section ahead and dim the rest. Never draw a guessed player position.

The first three checked routes are Ruins of Lordaeron, Shadowfang Keep and Deadmines. Other guides can use the floor browser immediately. Expand the highlighted routes after checking how the recorded segments connect in each dungeon.

## Keep the promise of a pin

**Pinned recipe** is the default beside the matching profession. The player can compare **Raise my skill** in the same space. Give the panel's one main button to whichever goal is visible. A planned batch counts crafts, even when the output is larger or the recipe stops giving skill partway through. Recheck supplies before sending the exact quantity. Keep auction checks player-initiated.

## What to check in the client

- Check the book icon in the addon list and on the minimap. Switch between High Contrast and Black Glass, then toggle Painted artwork and reload. Check each card in Professions at 90% and 125% scale.
- With nothing pinned, open Suggested. Try a local item, go back, open Nearby farms and reset its filters. Check that the pin confirmation matches the waypoint and that the row shows the next location.
- Search for linen and switch between Recipes and Items. Open a result and return. Check that typing still works through a bag update.
- Pin four crafts, open a component and come back. The original recipe and batch should still be there after a reload.
- Move a missing material from bank to bags. The card should move to the next need. Confirm that the vendor marker matches the displayed name and the total covers just the missing units.
- Fill the last shortage. The card should remain visible. A character who lacks the recipe should see learning guidance.
- Change the theme and window size. Read the longest source at normal playing distance and check the actual game icons, button and link hit areas.
- In a dungeon, switch floors and resize. Verify the map artwork and position layer in the live client.
- In Shadowfang Keep, check the route from Odo to Fenrus via the Vacant Den. Confirm a landmark, switch maps and resume. Verify that the boss count holds steady.
- In Ruins of Lordaeron, check the fireplace and statue against the world. The map should show the route and numbered landmarks without an invented player dot.
- Open a profession with one material missing, transfer that material and check the batch size. Switch to skill advice and back before clicking the batch button.
