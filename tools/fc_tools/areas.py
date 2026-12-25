"""The game's area number for each zone map and dungeon.

Wowhead numbers its zone pages by the game's area table, so a zone or dungeon that carries its
area number gets a direct address there (wowhead.com/forever/zone=<area>) instead of a search
by name. The owner checked this in a browser on 2026-12-02: zone=10 is Duskwood, 1581 The
Deadmines, 16620 Alcaz Prison and 17803 Blackrock Depths (the last two numbers are new in
WoW: Forever). Three game tables give the numbers:

    UiMapAssignment   which area a map of the game shows
    AreaTable         every area, the instance it is in, and the area it is part of
    Map               the area an instance names as its own; read only when two areas of an
                      instance have the dungeon's name (the City of Dalaran), since for older
                      dungeons it still gives the Classic number and not Forever's

A map or dungeon is given a number only when the tables point at exactly one; anything
doubtful is left without, and its page keeps the search.
"""


def zone_areas(assignments) -> dict[int, int]:
    """{uiMapID: areaID} for the maps the game assigns exactly one area."""
    seen: dict[int, set[int]] = {}
    for row in assignments:
        area = int(row["AreaID"] or 0)
        if area:
            seen.setdefault(int(row["UiMapID"]), set()).add(area)
    return {m: next(iter(found)) for m, found in sorted(seen.items()) if len(found) == 1}


def _plain(name: str) -> str:
    name = (name or "").strip().lower()
    return name[4:] if name.startswith("the ") else name


def dungeon_area(area_rows, instance: int, name: str, own: int | None = None) -> int | None:
    """The area number of a dungeon: the one top-level area of its instance or, among several,
    the only one that has the dungeon's name ("The" aside). When several have it, the one the
    instance names as its `own` (Map.AreaTableID). None when that is not clear-cut."""
    tops = [r for r in area_rows
            if int(r["ContinentID"] or 0) == instance and int(r["ParentAreaID"] or 0) == 0]
    if len(tops) > 1:
        tops = [r for r in tops if _plain(r["AreaName_lang"]) == _plain(name)]
    if len(tops) > 1:
        tops = [r for r in tops if int(r["ID"]) == own]
    return int(tops[0]["ID"]) if len(tops) == 1 else None


def add(maps: dict, dungeons: dict, assignments, area_rows, map_rows=()) -> None:
    """Write "area" onto each map and dungeon record that has a clear area number."""
    own = {int(r["ID"]): int(r["AreaTableID"] or 0) for r in map_rows}
    for ui_map, area in zone_areas(assignments).items():
        if ui_map in maps:
            maps[ui_map]["area"] = area
    for record in dungeons.values():
        area = dungeon_area(area_rows, record.get("instance"), record.get("name"), own.get(record.get("instance")))
        if area is not None:
            record["area"] = area
