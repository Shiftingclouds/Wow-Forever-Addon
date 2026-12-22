# Design Implementation Plan: Forever Compendium look ("Black Glass")

> **Status (2026-11-29): built.** Every step below is done except where the ledger records a ruling: `docs/superpowers/ledgers/2026-11-29-black-glass-ledger.md`. Not yet seen in the game.

## Summary

- **Scope:** the whole addon's look: the Compendium window, every page, the hover card, and the profession helper panel.
- **Target:** `ForeverCompendium/UI/` (all files), `design/tokens.json`, `ForeverCompendium/UI/Theme.lua`.
- **Winner:** Variant G from the design lab on 2026-11-29 (the layout of E, redrawn in black glass), then darkened twice at the owner's request.
- **Reference:** `design/mockups/chosen-look.html`. Open it in a browser; it shows the recipe page, the helper panel, a profession page, and the small pieces at real size. Where this plan and that page disagree, the page wins.
- **What the owner asked for, in their words:**
  - "B slate, but I would like a more sleek metallic black glass feel to it"
  - "the red raised buttons with gold text is nice in their ui"
  - "I like the clear color coding and mat tracking"
  - "darker still, it has a gradient where it gets lighter, instead use a metallic or glass finish on top of a very dark black"
  - "the glassy glint looks too fake just looks like lines. but the dark is better"
- **Problems this fixes (owner's list):** too cluttered, unclear what matters, looks generic, hard to read. Density stays compact.

### The look in one paragraph

A flat, solid, near-pure black window. No gradients across the surface and nothing drawn over it. The finish comes only from edges: a brushed-metal rim around each panel, a bright hairline under the title bar, and the top edge of each card and plain button catching the light. Content sits in rounded cards outlined in thin pale lines. Ice-blue links. Have/need counts are rounded tags, green when you have enough and red when you are short, at the start of every material row. The one main action on a screen (Pin, Craft) is the game's own red raised button with gold text; every other button is plain dark glass.

### Rejected along the way (do not bring back)

- Any gradient that makes the background lighter toward one side.
- See-through window background. The owner chose solid black over translucency.
- A diagonal glint or reflection drawn across the surface.
- Gradient lettering and coloured glows.
- The glossy two-tone steel title bar from variants A to E.
- The red button on everything (variant D). It is for the main action only.

## Design Tokens

Colours below are given as hex and as the 0..1 values `tokens.json` uses. "White N%" means `{1, 1, 1, N/100}` drawn over the black.

| Token | Value | 0..1 | Use |
|---|---|---|---|
| `bg` | `#010102`, solid | `0.004, 0.004, 0.008, 1.0` | window, helper, hover card |
| `card` | white 2.2% | `1, 1, 1, 0.022` | fill of cards |
| `border` | white 11% | `1, 1, 1, 0.11` | card outline, dividers |
| `edgeTop` | white 26% | `1, 1, 1, 0.26` | top edge of cards |
| `text` | `#f2f4f7` | `0.949, 0.957, 0.969, 1` | body text |
| `textDim` | `#9aa3b0` | `0.604, 0.639, 0.690, 1` | secondary text, section headings |
| `accent` (links) | `#7fc8ff` | `0.498, 0.784, 1.0, 1` | links, selected outline, skill bar |
| `selected` | accent 15% | `0.498, 0.784, 1.0, 0.15` | selected menu item |
| `good` | `#6fd08c` | `0.435, 0.816, 0.549, 1` | enough |
| `bad` | `#ff7d6b` | `1.0, 0.490, 0.420, 1` | short, missing |
| `warn` | `#ffb454` | `1.0, 0.706, 0.329, 1` | cautions |
| `btn` / `btnBorder` | white 7% / white 17% | | plain button at rest |
| `btnHover` / `btnBorderHover` | white 14% / white 32% | | plain button under the mouse |
| `btnTop` | white 16% | | 1px highlight on a plain button's top edge |
| `orange` `yellow` `green` `grey` | `#ff8040` `#ffe14a` `#40bf40` `#7a7f86` | | skill-up colours (unchanged meaning) |
| `rim` stops | `#b4bec9`, `#3c424a`, `#111317`, `#474e57`, `#c6cfd9` | | metal rim, corner to corner at 135 degrees |
| `hairline` | white 6% at the ends, white 42% in the middle | | line under the title bar |

Tags (the have/need counts and the "N materials short" badge):

- Enough: text `good`, outline `good` at 40%, fill `good` at 8%.
- Short: text `bad`, outline `bad` at 50%, fill `bad` at 10%.

Missing-material row: a 2px `bad` edge on the left, and a fill that runs from `bad` at 9% to nothing at 60% of the row width.

Sizes: body 13, small 12, section heading 12 in capitals, page title 22, helper item name 15. Row height 26 (24 where the reference shows a tighter list). Radii: window 11, card 8, tag and small button 10, plain button 5, icon 3. Window stays 880 by 580; helper stays 300 wide.

Fonts: Encode Sans Semi Condensed (body) and Encode Sans Condensed (headings), both under the SIL Open Font Licence, bundled with the addon. Fall back to the game's own font on clients whose language those files do not cover.

Item quality colours are the game's and do not change.

## Files to Change

- [ ] `design/tokens.json` and `ForeverCompendium/UI/Theme.lua`: new colours, sizes, radii, font paths, texture paths. Set `"chosen": "black glass (2026-11-29)"`. These two must stay identical; `tests/test_theme.py` checks it.
- [ ] `tools/fc_tools/art.py` (new): draws the handful of small images the look needs and writes them as TGA files into `ForeverCompendium/Art/`. No hand-made art files.
- [ ] `ForeverCompendium/Art/` (new, generated): rounded fill, rounded outline, rounded outline with bright top edge, metal rim, tag shape.
- [ ] `ForeverCompendium/Fonts/` (new): the two font families and `OFL.txt`.
- [ ] `ForeverCompendium/UI/Widgets.lua`: rounded panels, cards, tags, the red button, the metal rim, the skill ruler; plain buttons and small buttons restyled.
- [ ] `ForeverCompendium/UI/Window.lua`: rim, title bar with hairline, rounded menu highlight, where-you-are strip moved to the bottom.
- [ ] `ForeverCompendium/UI/Strip.lua`, `UI/SuggestRow.lua`: strip becomes the bottom status bar; the suggestion buttons show on the Suggested page only.
- [ ] `ForeverCompendium/UI/List.lua`: rows inside cards, the tag column, the missing-row edge, section headings in capitals.
- [ ] `ForeverCompendium/UI/Pages/Recipe.lua`, `Profession.lua`, `Crafting.lua`, `Home.lua`, `Item.lua`, `Npc.lua`, `Zone.lua`: each page regrouped into cards.
- [ ] `ForeverCompendium/UI/HoverCard.lua`: solid black with the rim.
- [ ] `ForeverCompendium/UI/ProfessionHelper.lua`: the panel as shown in the reference.
- [ ] `tests/lua/uistub.lua`: the new widget methods the look uses, per widget type.
- [ ] `tests/test_theme.py`, `tests/test_ui_smoke.py`, new `tests/test_art.py` and widget tests.
- [ ] `tools/fc_tools/deploy.py`: confirm `Art/` and `Fonts/` are copied.
- [ ] `README.md`, `ForeverCompendium/LICENSES/`: credit and licence for the fonts.
- [ ] `docs/checklists/project-1-acceptance.md`: add the look checks from "Testing" below.

## Implementation Steps

Each step ends with the full test suite passing (`.venv\Scripts\python.exe -m pytest -q`).

1. **Tokens.** Add the tokens above to `design/tokens.json` and mirror them in `UI/Theme.lua`. Extend `tests/test_theme.py` to cover the new groups (radii, tag colours, texture and font paths). Nothing looks different yet except colours.
2. **Art generator.** Write `fc_tools/art.py` with one function per image, producing 32-bit uncompressed TGA: a white rounded rectangle (fill), a 1px rounded outline, the same outline with a brighter top edge baked in, a tag shape, and the metal rim with its five-stop gradient baked in. White images are tinted in the game with the token colours, so one image serves every colour. Test that each file exists, has the expected size, and has transparent corners.
3. **Rounded drawing in `Widgets`.** Add `Widgets.Rounded(frame, fillName, outlineName, radiusName)` using nine-slice textures (`Texture:SetTextureSliceMargins`), so one small image stretches to any size without distorting its corners. Add `Widgets.Rim(frame)`. Keep `Widgets.Backdrop` and `Widgets.Fill` working so pages can move over one at a time. Add the new methods to the UI stub.
4. **Fonts.** Bundle the fonts, point the font tokens at them, and make `Widgets.Font` fall back to the game font if the file fails to load or the client language is not Latin-script.
5. **Buttons.** Restyle `Widgets.Button` (plain glass, 5 radius, top highlight, hover state) and `Widgets.Chip` (rounded, 10 radius). Add `Widgets.RedButton(parent, text, onClick)` built on the game's `UIPanelButtonTemplate`. Use it for Pin/Unpin on the recipe page and Craft in the helper, nowhere else.
6. **Tags and badges.** Add `Widgets.Tag(parent)` with `:SetCount(have, need)` choosing the enough or short colours, and `Widgets.Badge(parent, text, kind)`. Fixed width so a column of tags lines up.
7. **Cards and rows.** Add `Widgets.Card(parent, headingText)`. In `List.lua`, let a list be split into cards, each with its capital-letter heading; add the tag column at the start of material rows; add the missing-row edge and fill.
8. **Skill ruler.** Add `Widgets.SkillRuler(parent)` with `:Set(orange, yellow, green, grey, skill)`: four coloured segments scaled to their ranges, the threshold number above each, and a white marker at the player's skill. It replaces the row of four coloured numbers.
9. **Window.** Apply the rim and solid background, the capital-letter title, the hairline, the rounded search box, and the rounded menu highlight. Move the where-you-are strip to a status bar along the bottom with the Wowhead button at its right end. Show the suggestion buttons on the Suggested page only.
10. **Recipe page.** Summary card (badge, profession link, makes N, skill ruler, red Pin button), "You need" card (tag, icon, name, source, Show on map), "How you learn it" card (learn line, cost line).
11. **Profession page.** Summary card (skill, progress bar, view buttons with the chosen one outlined in blue), then cards for next steps, shopping list (with tags), and trainers.
12. **Remaining pages** (Home, Crafting, Item, Npc, Zone, search results): the same cards and rows. No new design is needed; follow the two pages above.
13. **Hover card and helper panel.** Hover card: solid black, rim, same text sizes. Helper: progress bar, "Make now", item, tag, hint line, red Craft button, "?" button, "Next" line.
14. **Deploy and check in the game.** Run `fc_tools.deploy`, then the look checks below.

## Component API

New in `Widgets`:

- `Rounded(frame, fillName, outlineName, radiusName)`: rounded fill and outline tinted from tokens.
- `Rim(frame)`: the metal rim.
- `Card(parent, headingText) -> frame`: `frame.body` is where rows go; `frame:SetHeading(text)`.
- `Tag(parent) -> frame`: `:SetCount(have, need)`, `:SetKind("ok" | "short")`.
- `Badge(parent, text, kind) -> frame`.
- `RedButton(parent, text, onClick) -> button`: `:SetText`, `:SetEnabled`.
- `SkillRuler(parent) -> frame`: `:Set(orange, yellow, green, grey, skill)`.

Unchanged signatures, new drawing: `Button`, `Chip`, `Panel`, `Heading`, `Text`, `Icon`, `LinkText`, `ItemButton`, `MapButton`.

State and events: none new. Pages keep refreshing through the existing paths (bag changes, recipe learned, profession window opened).

## Required UI States

- **Hover:** plain and small buttons brighten (fill white 14%, outline white 32%); links underline or brighten; rows do not change.
- **Selected:** menu item gets the blue 15% rounded highlight and white text; a chosen view button gets a blue outline and blue text.
- **Disabled:** red button uses the game's own disabled look; plain button drops to dim text and a white 8% outline.
- **Empty:** a card with nothing in it shows one dim line ("Nothing to buy", "No source recorded yet") rather than disappearing, so the page does not jump.
- **Loading:** an item whose name has not arrived shows its dim placeholder in the same row height; the tag still shows the count.
- **Short / enough:** tags and the missing-row edge as specified above.
- **Error:** unchanged. An addon error prints once in chat.

## Accessibility Checklist

- [ ] Contrast on the black: body text about 19:1, dim text about 8:1, links about 11:1, red and green tag text above 8:1.
- [ ] Colour is never the only signal: every tag carries its numbers ("0 / 2"), and the badge says "2 materials short" in words.
- [ ] Nothing smaller than 12 point.
- [ ] Every clickable thing is at least 20 high and shows a hover change.
- [ ] Text that does not fit is cut with an ellipsis, never overlapped.
- [ ] Works at the game's UI scale settings from 0.64 to 1.0 without the rim or rounded corners breaking up.

## Testing Checklist

- [ ] `tests/test_theme.py`: `tokens.json` and `Theme.lua` match, including the new groups.
- [ ] `tests/test_art.py`: every generated image exists, has the right size, and has transparent corners.
- [ ] Widget tests under the strict UI stub: `Tag:SetCount` picks the right kind; `SkillRuler:Set` places the marker; `RedButton` is used only by Pin and Craft.
- [ ] `tests/test_ui_smoke.py`: every page builds and refreshes with the new widgets.
- [ ] Full suite green (476 tests today, plus the new ones).
- [ ] In the game, added to the acceptance checklist:
  - [ ] Rounded corners and the rim are crisp, not blurry or stretched, at your UI scale.
  - [ ] The fonts load (text is the narrow sans, not the game's serif).
  - [ ] The red Pin and Craft buttons look and click like the game's own.
  - [ ] The window is solid black with no lighter patch anywhere.
  - [ ] Tags line up in a column and stay readable over a missing row's red fill.

## Things only the game can settle

- **Nine-slice textures.** `SetTextureSliceMargins` is in the mainline API that Forever uses; confirm it draws the corners cleanly. If not, fall back to four corner pieces and four edges per panel.
- **TGA loading.** Confirm the generated TGA files load. If they do not, convert them to BLP in the generator.
- **Font coverage.** Confirm the bundled fonts show every character the game data uses, such as accented creature names.
- **Letter spacing.** The reference spaces out the capital-letter headings slightly. The game cannot do that; plain capitals are acceptable.

---

*Generated by Design Variations plugin*
