"""Selling at a vendor (owner's request, 2026-12-28). What must never happen: a click that wears or uses
an item because no vendor is there, and anything sold that the player did not agree to."""
import pytest

from test_helpers import h, LINEN, ROD  # noqa: F401  (fixture)
from test_settings import printed, ui  # noqa: F401  (fixture)

JUNK, AXE, FANG = 7073, 2901, 5784


@pytest.fixture
def shop(h):  # noqa: F811
    """bags: item, count, quality, and more by name; selling takes the stack out."""
    h.stacks, h.sold, h.there, h.shift, h.refuse = [], [], True, False, set()

    def bags():
        return h.lua.table(*[h.lua.table_from(dict(s)) for s in h.stacks])

    def sell(stack):
        if stack.item in h.refuse:
            return True             # the click goes through, the vendor does not take it
        h.sold.append((stack.item, stack.count))
        h.stacks = [s for s in h.stacks if s["slot"] != stack.slot]
        return True

    def put(*rows):
        h.stacks = [dict(bag=0, slot=i + 1, item=r[0], count=r[1], quality=r[2], bound=False, locked=False, link=None, **(r[3] if len(r) > 3 else {}))
                    for i, r in enumerate(rows)]
    h.put = put
    h.game(BagStacks=bags, SellStack=sell, AtVendor=lambda: h.there, ShiftDown=lambda: h.shift, Repair=lambda: 250, IsPole=lambda i: i == ROD)
    h.lua.execute("local d = ... d.items[7073], d.items[2901], d.items[5784] = {name='Broken Fang'}, {name='Mining Pick'}, {name='Slimy Scale'}", h.ns.Data)
    h.visit = lambda: h.fire("MERCHANT_SHOW")
    return h


def test_grey_goes_and_the_rest_stays(shop):
    shop.put((JUNK, 5, 0), (LINEN, 20, 1))
    shop.visit()
    assert shop.sold == [(JUNK, 5)]
    assert printed(shop)[-1].endswith("Sold 1 stack for 50c.")
    assert shop.ns.DB().sellTotal == 50


@pytest.mark.parametrize("more", (dict(noValue=True), dict(locked=True), dict(inSet=True)))
def test_what_cannot_or_must_not_go(shop, more):
    shop.put((JUNK, 5, 0, {}))
    shop.stacks[0].update(more)
    shop.visit()
    assert not shop.sold


def test_the_players_lists(shop):
    shop.ns.Selling.SetMark(JUNK, "keep")
    shop.ns.Selling.SetMark(LINEN, "sell")
    shop.put((JUNK, 5, 0), (LINEN, 20, 1), (FANG, 1, 4))
    shop.ns.Selling.SetMark(FANG, "sell")
    shop.visit()
    assert shop.sold == [(LINEN, 20)], "an epic never goes by itself"


def test_own_list_goes_last_so_it_can_be_bought_back(shop):
    shop.ns.Selling.SetMark(LINEN, "sell")
    shop.put((LINEN, 1, 1), *[(JUNK, n, 0) for n in range(14, 0, -1)])
    shop.visit()
    assert len(shop.sold) == 15 and shop.sold[-1] == (LINEN, 1)
    assert shop.sold[0] == (JUNK, 1), "the cheapest junk first"


def test_without_the_window_nothing_is_clicked(shop):
    shop.put((JUNK, 5, 0))
    shop.there = False
    shop.visit()
    assert not shop.sold
    assert shop.ns.Selling.Sell(shop.lua.table(shop.lua.table(item=JUNK, count=1, bag=0, slot=1))) == 0


def test_closed_half_way_it_stops_and_says_what_went(shop):
    shop.put(*[(JUNK, 1, 0) for _ in range(9)])

    class Sold(list):
        def append(self, one):
            super().append(one)
            if len(self) == 7:
                shop.fire("MERCHANT_CLOSED")
    shop.sold = Sold()
    shop.visit()
    assert len(shop.sold) == 7
    assert "Sold 7 stacks for 70c." in printed(shop)[-1]


def test_a_vendor_that_takes_nothing_does_not_go_on_for_ever(shop):
    shop.refuse = {JUNK}
    shop.put((JUNK, 5, 0))
    shop.visit()
    assert not shop.sold and not any("Sold" in p for p in printed(shop))
    assert (shop.ns.DB().sellTotal or 0) == 0


def test_shift_and_the_switches(shop):
    shop.put((JUNK, 5, 0))
    shop.shift = True
    shop.visit()
    shop.shift = False
    shop.ns.Options.Set("sellGrey", False)
    shop.visit()
    assert not shop.sold


def test_repair_only_when_asked_for(shop):
    shop.visit()
    assert not any("Repaired" in p for p in printed(shop))
    shop.ns.Options.Set("autoRepair", True)
    shop.visit()
    assert "Repaired for 2s 50c." in printed(shop)[-1]


def test_the_card_offers_and_a_click_sells(shop):
    shop.facts = dict(quality=2, bind=2, level=10, **{"class": 4})
    shop.put((FANG, 1, 2), (FANG, 1, 2), (ROD, 1, 1))
    shop.visit()
    assert not shop.sold
    (text, note), = shop.rows("SellCard")
    assert text == "2 Slimy Scale" and note == "Sell for 20c"
    row = shop.card("SellCard").rows[1]
    row.Click(row)
    assert shop.sold == [(FANG, 1), (FANG, 1)] and not shop.up("SellCard")


def test_never_with_a_right_click(shop):
    shop.facts = dict(quality=2, bind=2, level=10, **{"class": 4})
    shop.put((FANG, 1, 2))
    shop.visit()
    row = shop.card("SellCard").rows[1]
    row.Click(row, "RightButton")
    assert not shop.sold and shop.ns.Selling.Mark(FANG) == "keep" and not shop.up("SellCard")
    assert shop.ns.Verdict.For(FANG).kind == "keep"


def test_a_tool_is_not_offered(shop):
    shop.profs = [(186, 40)]
    shop.ns.State.Refresh()
    shop.facts = dict(quality=1, bind=0, **{"class": 2})
    shop.put((AXE, 1, 1))
    shop.visit()
    assert not shop.up("SellCard")


def test_the_words(shop):
    slash = shop.lua.globals().SlashCmdList.FOREVERCOMPENDIUM
    slash("sell linen cloth")
    assert shop.ns.Selling.Mark(LINEN) == "sell" and "sold at every vendor" in printed(shop)[-1]
    slash("sell linen cloth")
    assert shop.ns.Selling.Mark(LINEN) is None and "off your list" in printed(shop)[-1]
    slash("keep |cffffffff|Hitem:7073::::|h[Broken Fang]|h|r")
    assert shop.ns.Selling.Mark(JUNK) == "keep"
    slash("sell")
    assert [r.name for r in shop.ns.Selling.List().values()] == ["Broken Fang"]


def test_the_game_side(ui):  # noqa: F811
    ui.lua.execute("""used, paid = {}, 0
        local bag = {{itemID=1, stackCount=5}, {itemID=2, stackCount=5, isLocked=true}}
        C_Container = {GetContainerItemInfo=function(_, s) return bag[s] end, UseContainerItem=function(_, s) used[#used + 1] = s end}
        MerchantFrame = CreateFrame("Frame", nil, UIParent)
        CanMerchantRepair = function() return true end
        GetRepairAllCost = function() return 300, true end
        GetMoney = function() return money end
        RepairAllItems = function() paid = paid + 1 end
        money = 100""")
    G, stack = ui.lua.globals(), lambda item, slot: ui.lua.table(bag=0, slot=slot, item=item)
    assert ui.ns.Game.SellStack(stack(1, 1)) and not ui.ns.Game.SellStack(stack(2, 2))
    assert not ui.ns.Game.SellStack(stack(9, 1)), "something else lies there now"
    assert list(G.used.values()) == [1]
    assert ui.ns.Game.AtVendor() is True
    G.MerchantFrame.Hide(G.MerchantFrame)
    assert ui.ns.Game.AtVendor() is False
    assert ui.ns.Game.Repair() is None and G.paid == 0
    G.money = 1000
    assert ui.ns.Game.Repair() == 300 and G.paid == 1
