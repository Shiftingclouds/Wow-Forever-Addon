"""Herbs and veins on the maps, what replaces Mastercraft's gathering part (owner's request, 2026-12-28)."""
import pytest

from test_settings import ui  # noqa: F401  (fixture)

HERBS, MINING = 182, 186


@pytest.fixture
def n(ui):  # noqa: F811
    ui.ns.UI.EnsureData()
    ui.profs, ui.at, ui.guid, ui.inside = [(MINING, 60)], (.5, .5), None, False
    ui.lua.execute("""local d = ...
        d.maps[1420] = {name="Tirisfal Glades", parent=1415, rect={0,3000,0,3000}}
        d.maps[947] = {name="Azeroth"}
        d.maps[1415] = {name="Eastern Kingdoms", parent=947}
        d.nodeKinds = { ["Copper Vein"]={kind="ore",skill=1,item=2770}, ["Tin Vein"]={kind="ore",skill=65,item=2771},
            Peacebloom={kind="herb",skill=1,item=2447} }
        d.nodes = { [1420] = { ["Copper Vein"]="500500900900", ["Tin Vein"]="510500", Peacebloom="500510" } }
        d.objs = d.objs or {}
        d.objs[1731] = {name="Copper Vein"}""", ui.ns.Data)
    ui.game(Professions=lambda: ui.lua.table(*[ui.lua.table(skillLine=a, name="x", skill=s, max=300) for a, s in ui.profs]),
            Character=lambda: "Me-Realm", Faction=lambda: "H", LootedObject=lambda: ui.guid,
            Zone=lambda: ui.lua.table(map=1420, x=ui.at[0], y=ui.at[1], name="Tirisfal Glades", inInstance=ui.inside))
    ui.ns.State.Refresh()

    def on():
        ui.ns.State.Refresh()
        return sorted((p.name, round(p.x, 3), round(p.y, 3), bool(p.own)) for p in ui.ns.Nodes.On(1420).values())
    ui.on = on
    return ui


def loot(fc, guid=1731):
    fc.guid = guid
    fc.lua.globals().WowStub.Fire("LOOT_READY")


def test_only_what_i_can_gather_unless_asked(n):
    assert [p[0] for p in n.on()] == ["Copper Vein", "Copper Vein"], "no herbs, and tin needs 65"
    n.ns.Options.Set("nodesEasy", False)
    assert "Tin Vein" in [p[0] for p in n.on()]
    n.ns.Options.Set("nodesFor", "all")
    assert "Peacebloom" in [p[0] for p in n.on()]
    n.profs = []
    n.ns.Options.Set("nodesFor", "mine")
    assert n.on() == [] and not n.ns.Nodes.Wanted()


def test_a_place_is_read_from_its_six_digits(n):
    assert [p[1:3] for p in n.on()] == [(.5, .5), (.9, .9)]


def test_my_own_finds_are_kept_once(n):
    n.at = (.2, .3)
    loot(n)
    loot(n)
    assert ("Copper Vein", .2, .3, True) in n.on() and n.ns.Nodes.Count() == 1
    n.at = (.204, .3)       # 12 yards on: the same vein
    loot(n)
    assert n.ns.Nodes.Count() == 1
    n.at = (.21, .3)
    loot(n)
    assert n.ns.Nodes.Count() == 2
    n.ns.Options.Set("nodesKnown", False)
    assert all(p[3] for p in n.on()) and len(n.on()) == 2, "only mine"
    n.ns.Nodes.Forget()
    assert n.on() == []


def test_what_is_not_a_find(n):
    loot(n, None)
    loot(n, 99999)          # a chest
    n.inside = True
    loot(n)
    n.inside = False
    n.ns.Options.Set("nodesLearn", False)
    loot(n)
    assert n.ns.Nodes.Count() == 0


def test_which_object_is_looted(ui):  # noqa: F811
    ui.lua.execute("""fishing = false
        function IsFishingLoot() return fishing end
        function GetNumLootItems() return 1 end
        function GetLootSourceInfo() return guid, 1 end""")
    G, L = ui.lua.globals(), ui.ns.Game.LootedObject
    G.guid = "GameObject-0-4170-0-59-1731-0000AF"
    assert L() == 1731
    G.guid = "Creature-0-4170-0-59-1731-0000AF"
    assert L() is None
    G.guid, G.fishing = "GameObject-0-4170-0-59-1731-0000AF", True
    assert L() is None


# On the minimap ------------------------------------------------------------------------------------------

def around(fc):
    out = []

    def walk(f):
        for c in (f.stubChildren or fc.lua.table()).values():
            if c.kind == "Texture" and c.IsShown(c) and c.node:
                p = c.points[1]
                out.append((c.node.name, round(p[4]), round(p[5])))
    for c in fc.lua.globals().Minimap.stubChildren.values():
        walk(c)
    return sorted(out)


def test_the_minimap_shows_what_is_near_and_turns_with_the_player(n):
    n.view = (100, 0)
    # 3000 yards wide and high: .01 is 30 yards; the vein lies 30 yards east and 30 north of the player
    n.at = (.49, .51)
    n.game(MinimapView=lambda: n.view, Position=lambda: n.ns.Travel.World(1420, *n.at)[1:])
    P = n.ns.UI.NodePins
    P.Refresh()
    P.Move()
    assert around(n) == [("Copper Vein", 21, 21)], "30 of 100 yards is 21 of 70 pixels"
    n.view = (100, 1.5707963)       # facing west: north is on the right hand
    P.Move()
    assert around(n) == [("Copper Vein", 21, -21)]
    n.view = (30, 0)
    P.Move()
    assert around(n) == [], "out of the circle"
    n.view = (100, 0)
    P.Move()
    n.ns.Options.Set("nodesMini", False)
    P.Refresh()
    assert around(n) == []


def test_nothing_runs_for_somebody_who_does_not_gather(n):
    busy = lambda: [f for f in n.lua.globals().Minimap.stubChildren.values() if f.scripts and f.scripts.OnUpdate]
    n.ns.UI.NodePins.Refresh()
    assert len(busy()) == 1
    n.profs = []
    n.ns.State.Refresh()
    n.ns.UI.NodePins.Refresh()
    assert not busy()


def test_the_data_comes_for_a_gatherer_once_things_are_calm():
    from conftest import FC
    fc = FC()
    fc.load_all()
    fc.game(Professions=lambda: fc.lua.table(fc.lua.table(skillLine=MINING, name="Mining", skill=5, max=75)), InCombat=lambda: fc.fight)
    fc.fight = True
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.ns.State.Refresh()
    fc.ns.UI.NodePins.Refresh()
    tick = fc.lua.globals().UIStub.Tick
    tick(1, 5)
    assert fc.ns.Data is None
    tick(1, 5)
    assert fc.ns.Data is None, "not in a fight"
    fc.fight = False
    tick(1, 1)
    assert fc.ns.Data is not None


# On the world map ----------------------------------------------------------------------------------------

@pytest.fixture
def world(n):
    n.lua.execute("""
        WorldMapFrame = CreateFrame("Frame", "WorldMapFrame", UIParent)
        WorldMapFrame.ScrollContainer = CreateFrame("Frame", nil, WorldMapFrame)
        local canvas = CreateFrame("Frame", nil, WorldMapFrame.ScrollContainer)
        canvas:SetSize(1000, 500)
        WorldMapFrame.ScrollContainer.Child = canvas
        zoom = 2
        function WorldMapFrame.ScrollContainer.GetCanvasScale() return zoom end
        mapShown = 1420
        function WorldMapFrame.GetMapID() return mapShown end
    """)
    n.ns.UI.NodePins.Refresh()

    def pins():
        n.ns.UI.NodePins.DrawMap()
        out = []
        for layer in (n.lua.globals().WorldMapFrame.ScrollContainer.Child.stubChildren or n.lua.table()).values():
            for t in (layer.stubChildren or n.lua.table()).values():
                if t.IsShown(t) and t.node:
                    out.append((t.node.name, round(t.points[1][4]), round(t.points[1][5]), t.GetWidth(t)))
        return sorted(out)
    n.pins = pins
    return n


def test_the_world_map_shows_them_at_one_size_however_far_it_is_zoomed(world):
    assert world.pins() == [("Copper Vein", 500, -250, 7), ("Copper Vein", 900, -450, 7)]
    world.lua.globals().zoom = 1
    assert {p[3] for p in world.pins()} == {14}
    world.lua.globals().mapShown = 1415
    assert world.pins() == []
    world.lua.globals().mapShown = 1420
    assert len(world.pins()) == 2
    assert world.ns.UI.NodePins.Toggle() is False and world.pins() == []
    assert world.ns.UI.NodePins.Toggle() is True and len(world.pins()) == 2
    world.ns.Options.Set("nodesMap", False)
    assert world.pins() == []


def test_a_crowd_thins_out_until_the_player_zooms_in(world):
    # ten veins ten pixels apart
    world.lua.execute("local d = ... d.nodes[1420] = {['Copper Vein']='100500110500120500130500140500150500160500170500180500190500'}", world.ns.Data)
    world.ns.Nodes.Forget()
    world.lua.globals().zoom = 1
    far = len(world.pins())
    world.lua.globals().zoom = 4
    assert far == 3 and len(world.pins()) == 10
    world.lua.globals().zoom = 1
    world.ns.Nodes.Found("Copper Vein", 1420, .152, .5)
    assert ("Copper Vein", 152, -250, 14) in world.pins(), "one of my own is never the one left out"


def test_the_one_map_of_the_whole_world_says_itself_where_a_place_is(world):
    world.lua.execute("""asked = {}
        local n = 0
        OpenMapAPI = { IsStitched = function() return true end, ArtTopLevel = function() return 5 end,
            CanvasFromWorldPos = function(c, north, west) asked[#asked + 1] = c n = n + 1 return .25 * n, .75 end }""")
    assert world.pins() == [("Copper Vein", 250, -375, 7), ("Copper Vein", 500, -375, 7)]
    assert set(world.lua.globals().asked.values()) == {0}, "the game's number of the Eastern Kingdoms"


# The pack ------------------------------------------------------------------------------------------------

def test_the_pack_has_places_for_every_kind():
    from conftest import FC, ROOT
    fc = FC()
    for part in ("Nodes", "Places"):
        fc.data(ROOT / "ForeverCompendium_Data" / f"{part}.lua")
    D = fc.ns.Data
    kinds = {name: k.kind for name, k in D.nodeKinds.items()}
    assert kinds["Copper Vein"] == "ore" and kinds["Peacebloom"] == "herb"
    total = 0
    for ui_map, names in D.nodes.items():
        assert D.maps[ui_map] is not None
        for name, text in names.items():
            assert name in kinds and len(text) % 6 == 0 and text.isdigit()
            total += len(text) // 6
    assert total > 20000
