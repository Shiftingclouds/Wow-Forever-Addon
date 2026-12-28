"""Farming and auction views, run in Lua 5.1 with the client and market stubbed; and the tool that
builds the farm sites."""
import pytest

from fc_tools import farms


def install_market(fc):
    fc.lua.execute("""
        asks, days = {[2589]=100, [2996]=390, [2320]=20}, {[2589]=0, [2996]=1, [2320]=2}
        Auctionator = {API={v1={
            GetAuctionPriceByItemID=function(caller, id)
                assert(caller == "ForeverCompendium")
                return asks[id]
            end,
            GetAuctionAgeByItemID=function(_,id) return days[id] end,
            RegisterForDBUpdate=function(_,fn) dbCallback=fn end,
            MultiSearchExact=function(_,terms) searched=terms end,
        }}}
    """)


@pytest.fixture
def setup(fc):
    fc.load_core()
    fc.data()
    fc.lua.execute("""
        local data = ...
        data.farms = {
            [2589]={{kind="drop",npc=110,map=1420,n=18,points={.2,.5,.4,.2},pct=40,sample=50},
                    {kind="drop",npc=111,map=1420,n=2,points={.1,.4},pct=100,sample=1,recent={1,1}},
                    {kind="drop",npc=112,map=1421,n=20,points={.21,.3},pct=90}},
            [2996]={{kind="herb",node="Test plant",map=1420,skill=50,n=2,points={.3,.4},pct=100}},
        }
        data.maps[1420]={name="Tirisfal Glades",low=1,high=10}
        data.maps[1421]={name="Silverpine Forest",low=10,high=20}
        data.npcs[110]={name="Farmer",min=7,max=8}
        data.npcs[111]={name="Scout",min=6,max=6}
        data.npcs[112]={name="Mage",min=17,max=20}
        data.recipes[2963].mats={2589,2,2320,1}
        data.recipes[2963].makesCount=2
        bags={[2589]=6,[2320]=1}
    """, fc.ns.Data)
    g = fc.lua.globals()
    fc.game(Level=lambda: 10, Zone=lambda: fc.lua.table(map=1420, x=.63, y=.48),
            BagCount=lambda item: g.bags[item] or 0,
            Character=lambda: "Test-A", KnowsSpell=lambda s: s == 2963,
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, skill=80)))
    fc.ns.State.Refresh()
    return fc


def rows(fc, mode="farm", **options):
    return list(fc.ns.Farms.Build(fc.lua.table(mode=mode, **options)).values())


def test_location_filters_and_quality(setup):
    fc = setup
    assert [r.e.source for r in rows(fc, exact=2589)] == ["Farmer", "Scout", "Mage"]
    assert [r.e.source for r in rows(fc, reports=True)] == ["Scout"]
    assert [r.e.source for r in rows(fc, text="silverpine")] == ["Mage"]
    assert [r.e.source for r in rows(fc, mine=True)] == ["Farmer", "Scout"]
    assert len(rows(fc, here=True)) == 3
    assert not rows(fc, text="[.")
    assert len(rows(fc, kind="herb")) == 1
    fc.game(Professions=lambda: fc.lua.table(fc.lua.table(skillLine=182, skill=50)))
    fc.ns.State.Refresh()
    assert len(rows(fc, kind="herb", mine=True)) == 1


def test_an_event_creature_stands_behind_every_regular_one(setup):
    fc = setup
    fc.lua.execute("""
        FCData.npcs[113] = {name="Baron Charr", min=8, max=8}
        table.insert(FCData.farms[2589], {kind="drop",npc=113,map=1420,n=1,points={.2,.2},pct=75,
            event="the Elemental Invasion"})
        FCData.farms[2320] = {{kind="drop",npc=113,map=1420,n=1,points={.2,.2},pct=75,event="the Elemental Invasion"}}
    """)
    assert [r.e.source for r in rows(fc, exact=2589)] == ["Farmer", "Scout", "Mage", "Baron Charr"]
    assert [r.event for r in rows(fc)] == [False] * 4 + [True] * 2, "behind the other materials too"
    install_market(fc)
    assert [r.e.source for r in rows(fc, "sell", exact=2589)] == ["Farmer"]
    assert [r.e.source for r in rows(fc, "sell", exact=2320)] == ["Baron Charr"], "better than nothing"
    near = fc.ns.Farms.Nearby(1420)
    assert (near.count, set(near.examples.values())) == (2, {2589, 2996}), "Home names no event creature's loot"


def test_the_one_site_beside_a_price_is_one_the_character_can_use(setup):
    fc = setup
    install_market(fc)
    fc.lua.execute("""
        FCData.farms[2589] = {{kind="drop",npc=112,map=1420,n=20,points={.21,.3},pct=90},
                              {kind="drop",npc=110,map=1421,n=3,points={.2,.5},pct=20}}
    """)
    assert [(r.e.source, r.reachable) for r in rows(fc, "sell", exact=2589)] == [("Farmer", True)]


def test_a_run_is_dated_by_its_start(setup):
    fc, g = setup, setup.lua.globals()
    g.wall = "2026-12-20 23:10"
    fc.lua.execute("date = function() return wall end")
    fc.ns.Farms.Start(2589, 0)
    g.wall = "2026-12-21 00:40"
    fc.ns.Farms.Finish(5400)
    assert rows(fc, "runs")[0].run.date == "2026-12-20 23:10"


def shown_facts(fc):
    return {r.record.e.source: r.info.GetText(r.info) for r in fc.ns.UI.PageFrame("farms").list.rows.values()
            if r.IsShown(r)}


@pytest.fixture
def page(fc):
    fc.load_all()
    g = fc.lua.globals()
    small_pack = g.UIStub.onLoadData

    def load_pack():
        small_pack()
        fc.lua.execute("""
            local site = function(t) t.points = {.2, .5}; t.n = t.n or 2; t.map = t.map or 1420; return t end
            FCData.maps[1420] = {name="Tirisfal Glades", low=1, high=10}
            FCData.maps[1421] = {name="Silverpine Forest", low=10, high=20}
            for id, name in pairs({[110]="Guardian", [111]="Trogg", [112]="Mage", [113]="Baron Charr"}) do
                FCData.npcs[id] = {name=name, min=5, max=6}
            end
            FCData.farms = {
                [2589] = {site{kind="drop",npc=110,pct=14.6,got=25,sample=170},
                          site{kind="drop",npc=111,pct=.86,got=1,sample=4,n=1},
                          site{kind="drop",npc=112,pct=8.21},
                          site{kind="drop",npc=113,pct=74.29,event="the Elemental Invasion"}},
                [2996] = {site{kind="ore",node="Fel Vein",map=1421,skill=1,got=0,sample=4},
                          site{kind="ore",node="Thorium Vein",map=1421,skill=1,pct=2.6,got=0,sample=45},
                          site{kind="drop",npc=112,map=1421,pct=100,got=1,sample=1,recent={1,1}}},
                [2320] = {site{kind="herb",node="Peacebloom",skill=1,pct=100}},
            }
        """)
    g.UIStub.onLoadData = load_pack
    fc.game(Level=lambda: 14, Zone=lambda: fc.lua.table(map=1420, x=.6, y=.4))
    return fc


def test_a_farm_row_tells_the_count_from_the_listed_chance(page):
    facts = {}
    for name in ("guardian", "trogg", "charr", "vein", "peacebloom"):
        page.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("farm " + name)
        facts.update(shown_facts(page))
    assert facts["Guardian"] == "Drops   ·   25 from 170 loots (15%)   ·   2 mapped points"
    assert facts["Trogg"] == "Drops   ·   Small sample   ·   1 from 4 loots   ·   ~0.86% listed   ·   1 mapped point"
    assert facts["Baron Charr"] == ("Drops   ·   Only during the Elemental Invasion   ·   ~74.29% listed"
                                    "   ·   2 mapped points")
    assert facts["Fel Vein"] == "Mining   ·   Small sample   ·   0 from 4 loots, chance not recorded   ·   2 mapped points"
    assert facts["Thorium Vein"] == "Mining   ·   0 from 45 loots   ·   ~2.6% listed   ·   2 mapped points"
    assert facts["Peacebloom"] == "Herbs   ·   2 mapped points"


def test_one_of_anything_is_singular_on_the_farm_page(page):
    fc, g = page, page.lua.globals()
    slash = g.SlashCmdList.FOREVERCOMPENDIUM
    install_market(fc)
    note = lambda: (lambda n: n.GetText(n))(fc.ns.UI.PageFrame("farms").note)
    slash("farm silverpine")
    assert "4 weeks · 1 from 1 loot" in shown_facts(fc)["Mage"]
    slash("farm trogg")
    assert note().startswith("1 site ")
    slash("gold")
    f = fc.ns.UI.PageFrame("farms")
    f.SetFilter(f, "trogg")
    assert note().startswith("1 material ")
    slash("farm")
    assert note().startswith("Level 14   ·   5 sites ")
    f.filters.mine.Click(f.filters.mine)
    assert note().startswith("8 sites ")


def test_back_returns_to_the_farm_list_the_player_left(page):
    fc = page
    slash = fc.lua.globals().SlashCmdList.FOREVERCOMPENDIUM
    slash("farm silverpine")
    f = fc.ns.UI.PageFrame("farms")
    listed = lambda: [(r.item, r.e.source) for r in f.list["items"].values()]
    left = listed()
    f.filters.here.Click(f.filters.here)
    f.filters.here.Click(f.filters.here)
    fc.ns.UI.Open("item", 2589)
    fc.ns.UI.Open("farms", 2589)
    assert {i for i, _ in listed()} == {2589}
    fc.ns.UI.Back()
    fc.ns.UI.Back()
    assert fc.ns.UI.Current() == "farms"
    assert listed() == left and f.filterBox.GetText(f.filterBox) == "silverpine"
    # a link to the same material later shows all its sites again
    f.SetMode(f, "saved")
    fc.ns.UI.Open("item", 2589)
    fc.ns.UI.Open("farms", 2589)
    assert {i for i, _ in listed()} == {2589} and f.opt.mode == "farm"


def test_saved_and_pinned_shortages(setup):
    fc = setup
    assert not rows(fc, "saved")
    fc.ns.Farms.Toggle(2996)
    assert [r.item for r in rows(fc, "saved")] == [2996]
    fc.ns.DB().pinnedRecipe, fc.ns.DB().pinnedCrafts = 2963, 5
    assert rows(fc, "saved")[0].need == 4
    fc.ns.Farms.Toggle(2996)
    fc.lua.globals().bags[2589] = 10
    assert not rows(fc, "saved")


def test_asks_are_fresh_and_unique_per_material(setup):
    fc = setup
    assert not rows(fc, "sell") and not rows(fc, "craft")
    install_market(fc)
    g = fc.lua.globals()
    assert [r.item for r in rows(fc, "sell")] == [2996, 2589]
    assert [(r.item, r.value) for r in rows(fc, "sell", bags=True)] == [(2589, 600)]
    g.days[2996] = 3
    assert [r.item for r in rows(fc, "sell")] == [2589]
    g.days[2589] = None
    assert not rows(fc, "sell")
    g.days[2589] = -1
    assert not rows(fc, "sell")
    fc.lua.execute("Auctionator.API.v1.GetAuctionAgeByItemID=function() error('not ready') end")
    assert not rows(fc, "sell") and len(rows(fc)) == 4


def test_margin_includes_all_reagents_yield_and_age(setup):
    fc = setup
    install_market(fc)
    g = fc.lua.globals()
    row, = rows(fc, "craft", bags=True)
    assert (row.gross, row.cost, row.value, row.age, row.ready) == (780, 220, 560, 2, True)
    assert row.terms[1] == "Bolt of Linen Cloth" and row.terms[2] == "Linen Cloth"
    g.bags[2589] = 0
    assert not rows(fc, "craft", bags=True)
    assert rows(fc, "craft")[0].cost == 220
    for value in [3, None]:
        g.days[2320] = value
        assert not rows(fc, "craft")  # cannot fall back to a vendor or invented number
    g.days[2320] = 0
    g.asks[2996] = 110
    assert not rows(fc, "craft")
    g.asks[2996] = 500
    fc.ns.Data["items"][2996].bound = True
    assert not rows(fc, "craft")
    fc.ns.Data["items"][2996].bound = None
    fc.game(KnowsSpell=lambda _: False)
    assert not rows(fc, "craft")


def test_run_tracks_net_bags_and_reprices_against_current_scans(setup):
    fc = setup
    install_market(fc)
    g, farms = fc.lua.globals(), fc.ns.Farms
    farms.Start(2589, 30)
    g.bags[2589] = 12
    assert farms.Progress(89).rate is None
    fc.game(Zone=lambda: fc.lua.table(map=1421))
    p = farms.Finish(150)
    assert (p.net, p.rate, p.value) == (6, 180, 18000)
    assert farms.Progress(200) is None
    g.asks[2589] = 50
    result, = rows(fc, "runs")
    assert (result.run.map, result.run.x, result.run.y, result.value) == (1420, .63, .48, 9000)
    g.days[2589] = 4
    assert rows(fc, "runs")[0].value is None
    for i in range(22):
        farms.Start(2589, 10)
        farms.Finish(200 + i)
    assert len(rows(fc, "runs")) == 20 and rows(fc, "runs")[0].run.seconds == 211
    fc.game(Character=lambda: "Test-B")
    assert not rows(fc, "runs")


def test_interactive_farms_and_market_with_real_pack(fc):
    fc.load_all()
    g = fc.lua.globals()

    def load_pack():
        for path in fc.toc_files("ForeverCompendium_Data/ForeverCompendium_Data.toc"):
            fc._run(path, ("ForeverCompendium_Data", fc.lua.table()))
    g.UIStub.onLoadData = load_pack
    fc.game(Level=lambda: 14, Zone=lambda: fc.lua.table(map=1420, x=.6, y=.4),
            KnowsSpell=lambda s: s == 2963,
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, skill=60)))
    slash = g.SlashCmdList.FOREVERCOMPENDIUM
    slash("farm copper ore")
    f = fc.ns.UI.PageFrame("farms")
    r = f.list.rows[1]
    assert r.record.item == 2770 and r.record.here
    g.UIStub.InstallTomTom()
    r.action.Click(r.action)
    r.action.Click(r.action)
    calls = [c for c in g.UIStub.mapCalls.values() if "TomTom" in c]
    assert len(calls) == 2 and calls[0] != calls[1] and "1420" in calls[0]
    r.watch.Click(r.watch)
    r.timer.Click(r.timer)
    assert f.run.IsVisible(f.run)
    f.stop.Click(f.stop)
    f.SetMode(f, "runs")
    assert r.record.run.map == 1420
    r.action.Click(r.action)
    assert any("1420 0.6 0.4" in c for c in g.UIStub.mapCalls.values())
    slash("gold")
    assert "Auctionator" in f.empty.GetText(f.empty)
    install_market(fc)
    slash("gold")
    assert {x.item for x in f.list["items"].values()} == {2589, 2996}
    g.days[2589] = 3
    g.dbCallback()
    assert [x.item for x in f.list["items"].values()] == [2996]
    g.days[2589] = 0
    g.dbCallback()
    f.SetMode(f, "craft")
    assert r.record.spell == 2963
    r.check.Click(r.check)
    assert g.searched is None
    fc.lua.execute("AuctionFrame = CreateFrame('Frame')")
    r.check.Click(r.check)
    assert g.searched[1] == "Bolt of Linen Cloth" and g.searched[2] == "Linen Cloth"
    r.action.Click(r.action)
    assert fc.ns.UI.Current() == ("recipe", 2963)
    fc.ns.UI.Open("item", 2589)
    fc.ns.UI.Open("farms", 2589)
    assert all(x.item == 2589 for x in f.list["items"].values())
    f.filters.reports.Click(f.filters.reports)
    assert len(f.list["items"]) and all(x.e.site.recent for x in f.list["items"].values())
    assert not any("error in" in x for x in g.WowStub.printed.values())


def test_asking_for_the_same_material_again_shows_it_again(fc):
    """A link to a material's farms works every time, also after Reset or another tab;
    Back and a redraw keep what the player had set."""
    fc.load_all()
    g = fc.lua.globals()

    def load_pack():
        for path in fc.toc_files("ForeverCompendium_Data/ForeverCompendium_Data.toc"):
            fc._run(path, ("ForeverCompendium_Data", fc.lua.table()))
    g.UIStub.onLoadData = load_pack
    ui = fc.ns.UI
    ui.Open("farms", 2589)
    f = ui.PageFrame("farms")
    only_linen = lambda: len(f.list["items"]) > 0 and all(x.item == 2589 for x in f.list["items"].values())
    assert only_linen()
    f.reset.Click(f.reset)
    assert not only_linen()
    ui.Refresh()
    assert not only_linen(), "a redraw keeps the player's own filter"
    ui.Open("item", 2589)
    ui.Back()
    assert not only_linen(), "so does Back"
    ui.Open("item", 2589)
    ui.Open("farms", 2589)
    assert only_linen()
    f.SetMode(f, "runs")
    ui.Open("item", 2589)
    ui.Open("farms", 2589)
    assert f.opt.mode == "farm" and only_linen()


# The tool that builds the sites (tools/fc_tools/farms.py) -----------------------------------------

ESSENCE, FIELD, VALLEY = 7076, 10, 11


@pytest.fixture
def creatures():
    """Two zones, a regular creature, a creature of an event and one that walks at night."""
    db = {"npc": {}, "obj": {}, "odrop": {}, "gnode": {}, "skin": {},
          "drop": {ESSENCE: [1, 1470, 2, 7429, 3, 700]},
          "seen": {"c1": {ESSENCE: [25, 170]}, "c3": {ESSENCE: [1, 4]}},
          "spw": {"c1": [[0, 100, 100, 150, 150]], "c2": [[0, 200, 200, 1500, 500]], "c3": [[0, 1400, 500]]},
          "nevent": {2: [72], 3: [27]},
          "gevent": {72: "Elemental Invasion: Baron Charr (Un'goro Crater)", 27: "Night"},
          "spf": {"Zones": {FIELD: dict(map=0, minX=0, maxX=1000, minY=0, maxY=1000, low=50, high=55),
                            VALLEY: dict(map=0, minX=1000, maxX=2000, minY=0, maxY=1000, low=50, high=55)}}}
    places = {"maps": {FIELD: {"name": "Field", "low": 50}, VALLEY: {"name": "Valley", "low": 50}},
              "npcs": {n: {"name": f"Mob {n}", "min": 50} for n in (1, 2, 3)}}
    return db, places


def site(rows, zone):
    row, = [r for r in rows if r["map"] == zone]
    return row


def test_a_creature_of_an_event_is_marked_and_stands_behind_every_regular_one(creatures):
    rows = farms.build(*creatures, {ESSENCE})[ESSENCE]
    assert (site(rows, FIELD)["npc"], site(rows, FIELD).get("event")) == (1, None), "15% always beats 74% at times"
    assert site(rows, VALLEY)["npc"] == 3 and "event" not in site(rows, VALLEY), "Night comes every day"
    creatures[0]["drop"][ESSENCE] = [2, 7429]
    rows = farms.build(*creatures, {ESSENCE})[ESSENCE]
    assert {r["event"] for r in rows} == {"the Elemental Invasion"}


def test_a_creature_row_says_how_often_the_material_came(creatures):
    rows = farms.build(*creatures, {ESSENCE})[ESSENCE]
    assert [site(rows, FIELD)[f] for f in ("got", "sample", "pct")] == [25, 170, 14.7]
    assert [site(rows, VALLEY)[f] for f in ("got", "sample", "pct")] == [1, 4, 7]


def test_a_skinning_chance_from_a_few_animals_is_not_recorded_and_stands_behind_real_ones(creatures):
    """The same rows as on the recipe pages: one skinned animal is no 100%."""
    db, places = creatures
    leather = 4234
    db["skin"] = {leather: [1, 6100, 2, 10000, 3, 10000]}
    rows = farms.build(db, places, {leather})[leather]
    assert (site(rows, FIELD)["npc"], site(rows, FIELD)["pct"]) == (1, 61)
    assert (site(rows, VALLEY)["kind"], site(rows, VALLEY)["pct"]) == ("skin", None), "still a place to go"


def test_creatures_of_an_open_zone_that_lies_inside_another_are_farmed_too(creatures):
    """ForeverDB lists Shen'dralas among the indoor places, with the dungeons."""
    db, places = creatures
    db["ind"] = {"c1": [500], "c3": [600]}
    db["umap"] = {VALLEY: ["Valley", 1, 3, 0]}
    db["spf"]["Zones"][VALLEY]["area"] = 600
    rows = farms.build(db, places, {ESSENCE})[ESSENCE]
    assert site(rows, VALLEY)["npc"] == 3 and site(rows, FIELD)["npc"] == 2, "1 is only in a dungeon"


def test_real_farm_rows_carry_only_occasions_worth_naming(fc):
    for path in fc.toc_files("ForeverCompendium_Data/ForeverCompendium_Data.toc"):
        fc._run(path, ("ForeverCompendium_Data", fc.lua.table()))
    data = fc.lua.globals().FCData
    rows = [r for sites in data.farms.values() for r in sites.values()]
    events = {data.npcs[r.npc].name: r.event for r in rows if r.event}
    assert set(events) >= {"Avalanchion", "Princess Tempestria", "Dark Iron Kidnapper"}
    # what they were first for, a creature that is always there now gives in the same zone
    assert "Baron Charr" not in events and "The Windreaver" not in events
    assert set(events.values()) == {"the Elemental Invasion", "the Feast of Winter Veil"}
    assert not [r for r in rows if r.npc and data.npcs[r.npc].name == "Ghoul" and r.event]
    trogg = [r for r in data.farms[2770].values() if r.npc and data.npcs[r.npc].name == "Berserk Trogg"]
    assert all(0 <= r.got <= r.sample and r.sample >= 4 for r in trogg)


def test_damaged_saved_farms_do_not_stop_the_page(setup):
    fc = setup
    fc.lua.execute("ForeverCompendiumDB = ForeverCompendiumDB or {}; ForeverCompendiumDB.farmWatch = 5")
    fc.ns.Farms.Toggle(2589)
    assert fc.lua.eval("ForeverCompendiumDB.farmWatch[2589]") is True
    fc.lua.execute("""local ns = ...; ForeverCompendiumDB.farmWatch = "x"
        local runs = ns.State.Mine("farmHistory")
        runs[1], runs[2], runs[3] = 7, { item = 2589 }, { item = 2589, zone = "Tirisfal Glades", rate = 3 }
        rows = ns.Farms.Build({ mode = "runs", text = "" }); ns.Farms.Build({ mode = "farm", text = "" })""", fc.ns)
    assert fc.lua.eval("#rows") == 1
