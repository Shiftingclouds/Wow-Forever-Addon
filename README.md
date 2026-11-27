# Forever Compendium

A plain reference addon for crafting and professions in World of Warcraft: Forever. Type `/fc` in game.

Licence: GPL-3.0.

## Credits

- The minimap button (`ForeverCompendium/UI/MinimapButton.lua`) is adapted from Forever Dungeon Routes by Checkov23, MIT licence; its licence is in `ForeverCompendium/LICENSES/ForeverDungeonRoutes-MIT.txt`.

## Development

```
uv venv --python 3.14 .venv
uv pip install --python .venv\Scripts\python.exe -e . pytest
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m fc_tools.deploy
```
