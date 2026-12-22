"""Farming and auction views, run in Lua 5.1 with the client and market stubbed."""
import pytest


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
