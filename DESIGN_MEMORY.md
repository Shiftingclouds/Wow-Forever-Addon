# Design Memory

Two looks, both chosen by the owner:

- **Night Sky** (2026-12-21) is the look of the whole addon since 2026-12-24: the window, every page and the pop-ups. Its shared pieces are in `UI/Night.lua`. Reference page: `design/mockups/suggested/index.html`. Build plan: `DESIGN_PLAN.md`.
- **Black Glass** (2026-11-29) is a theme of its own, and its rules for rows, count tags and links still hold. Reference page: `design/mockups/chosen-look.html`. Build plan: `docs/superpowers/plans/2026-11-29-black-glass-look.md`.

Where they disagree, Night Sky wins.

## Night Sky

### Tone

- **Adjectives:** starry, storybook, colourful, roomy, playful.
- **Owner's words:** "Love the star background"; small letters "more mystical but still readable"; edges that move "like LED lights do when set to rainbow".
- **Wanted now, though Black Glass forbids them:** star-field backgrounds, rainbow edges, glows, moving colours, star-filled title lettering, a painting that rises out of its card.
- **Still avoid:** art hanging outside the window; the hero painting or icons in grey at rest; flashing; text set straight on a bright picture; copying another addon.

### Layout

- **Density:** comfortable. Window 960 by 680; big picture tiles rather than rows.
- **Order:** the one thing that matters now on top, professions below it, then Favourites and Recent.
- **In a dungeon the map comes first,** and the sections below fold up. One button brings them back.
- **Corners:** card 10, button 10, tile 8; search box, Close, tags and small buttons fully round.

### Lettering

- **Titles and headings:** Almendra Bold, 18 (section headings) to 36. Written as words, not in capitals.
- **Everything else:** Philosopher, 13 to 16 (21 for the numbers in the bottom strip). Never smaller than 13.
- **The addon's name** is filled with stars and has a pale edge.
- **Menu headings** (Explore, Library) shimmer slowly.

### Colour

- Night violet and blue over near-black `#05040a`; text `#f5f3fc`, dim `#b9b5d3`, links `#c3c9ff`, accent `#b3abff`.
- **Main button:** violet with a pale edge and white text, one per page. It replaces the red one: "the colors need to match the overall vibe now".
- **Missing:** rose tag with hollow stars and words ("Need 2 more"). **Have:** a filled gold star.
- **Rainbow:** `#ff6f9c #ffab5e #ffe27a #7fe6a4 #6cc0ff #b48bff`, for edges and pointed-at icons only.

### Movement

- **Icons:** full colour at rest. Pointed at, a rainbow rolls across them in waves and spills out as a glow: 1.1 s in the menu ("perfect speed"), 1.5 s on larger icons.
- **Thin edges everywhere:** everything with an outline has a 1 px rainbow edge that moves slowly by itself: windows, cards, tiles, lists, buttons, search boxes ("really thin outlines everywhere of moving rainbow light", 2026-12-24). This replaces "one thing moves by itself, not two". Small tags with a number or a word (`easy`, `Need 2 more`) keep a plain outline, because their colour says something.
- **Bold edge:** the top card always has it. A card or tile gets it when pointed at, in place of its thin one; a tile's is the boldest.
- **Buttons look raised:** light on the upper edge, shade on the lower one. Pointed at, a soft light in the rainbow's colours shines round them; pressed, they go down by a pixel. The one chosen of several keeps a weaker light, and so does the main button.
- **Windows** cast a soft shadow on the game.
- All of this is Night Sky only. The other themes stay plain.
- **Large paintings** only fade from colour to colour (2.4 s).
- **Every movement** can be switched off in Settings.

### Where things go

- The data source line belongs in Settings, not under the menu.
- The bottom strip should catch the eye: a picture and a colour for each entry.

# Black Glass

The rules below hold where Night Sky says nothing else.

## Brand Tone

- **Adjectives:** sleek, metallic, black glass, modern, compact.
- **Owner's words:** "a more sleek metallic black glass feel"; "use a metallic or glass finish on top of a very dark black".
- **Avoid:**
  - Any gradient that makes the background lighter toward one side. The owner noticed and rejected it twice.
  - See-through backgrounds. Solid black won over translucency.
  - Glints, reflections, or streaks drawn across a surface ("looks too fake, just looks like lines").
  - Gradient lettering and coloured glows.
  - Clutter: more than one coloured button on a screen, or several status rows stacked above the content.
  - Copying another addon's layout, colours, or artwork. Other addons are inspiration for feel only.

## Layout & Spacing

- **Density:** compact. Rows 26 high (24 in tight lists), 8 gutters.
- **Structure:** each page is a short stack of rounded cards on flat black. One summary card on top, then one card per section.
- **Corner radius:** window 11, card 8, tag and small button 10, plain button 5, icon 3.
- **Shadows:** none. Depth comes from edges: a brushed-metal rim on each panel, a bright hairline under the title bar, and a brighter top edge on cards and plain buttons.
- **Fixed sizes:** window 960 by 680; helper panel 340 wide, hover card 300, address box 440.

## Typography

- **Fonts and sizes:** those of Night Sky, in every theme. Body 14, small text 13.
- **Characters:** neither font has an arrow; write "62 to 72". A test checks every character the addon shows.
- **Numbers:** counts and skill ranges in semibold so they line up and stand out.
- **Fallback:** the game's own font where the bundled fonts do not cover the client's language.

## Color

The values below are the Black Glass theme, the base. Night Sky is the default. Four more themes (Warcraft Dark, Slate, Arcane, High Contrast) change the background, text, accent and the structural tints; they never change the semantic or game colours. The owner asked for themes on 2026-11-29 without naming any, so these four are the builder's picks and may be replaced.

- **Background:** `#010102`, solid.
- **Text:** `#f2f4f7`; dim `#9aa3b0`.
- **Links and accent:** ice blue `#7fc8ff`.
- **Neutral strategy:** everything structural is white at low strength over the black (card fill 2.2%, outline 11%, top edge 26%, button fill 7%).
- **Semantic colours:** enough `#6fd08c`, short or missing `#ff7d6b`, caution `#ffb454`.
- **Game colours kept as they are:** item quality colours; skill-up orange, yellow, green, grey.
- **Metal rim:** `#b4bec9`, `#3c424a`, `#111317`, `#474e57`, `#c6cfd9`, corner to corner.

## Interaction Patterns

- **Main action:** `Widgets.MainButton`, one per screen (Pin, Craft): violet in Night Sky, the theme's own colour elsewhere. It replaced the game's red button on 2026-12-24.
- **Other buttons:** plain dark glass; small rounded ones for minor actions such as "Show on map" and "Favourite".
- **Counts:** have/need is a rounded tag at the start of the row, green or red, always with its numbers.
- **Missing things:** red edge and faint red fill on the row; a badge in words ("2 materials short") in the summary card.
- **Lists:** rows inside cards, source on the same line. A long row goes on in the next line, a row of links on at most three.
- **Where you are:** a status bar along the bottom of the window, not a strip above the content.
- **Suggestions:** on the Suggested page only.
- **Everything is a link:** item, creature, zone, recipe, and profession names are always links, in the accent colour or the item's quality colour.

## Accessibility Rules

- **Contrast:** body text about 19:1 on the background; nothing below 7:1. In Night Sky, no words below 4.5:1. On the lit sky that leaves white, `text`, `textDim`, `link`, `missName`, `missText`, `starHave`, `good`, `warn` and `yellow` for words; the other colours are for stars and shapes there.
- **Colour plus words:** red and green never carry meaning alone; the numbers or words are always there.
- **Hover:** every clickable thing changes under the mouse.
- **No flashing:** colours may move, but smoothly. Asked for strobing icons, the owner settled on a fast fade, then on rolling waves.
- **Overflow:** long rows go on in the next line; names in headings and the bottom strip are cut with an ellipsis. Never overlap.

## Repo Conventions

- **Tokens:** `design/tokens.json` is mirrored by `ForeverCompendium/UI/Theme.lua`; change both together. A test checks they match.
- **Widgets:** pages build from `UI/Widgets.lua` and `UI/List.lua`; no page draws its own backgrounds or fonts.
- **Art:** small images are generated by `tools/fc_tools/art.py`, never hand-made, and tinted in the game from tokens.
- **What the game can draw:** flat colour, simple gradients, one-pixel lines, nine-slice rounded shapes. No blur, no soft shadows.
- **Existing primitives:** Button, RedButton, Chip, Tab, Panel, Heading, Text, Icon, Tag, SkillRuler, LinkText, ItemButton, MapButton; for Night Sky also Sky, Trim, GlowIcon, MainButton, NeedTag, Star.

---

*Updated by Design Variations plugin*
