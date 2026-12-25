import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data()
    fc.game(Build=lambda: "1.60.1.71139")
    return fc


def set_auc(fc, src):
    fc.lua.execute(src)


AUC_OK = ('Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function(id, item) '
          'if item == 2589 or item == 2320 then return 150 end error("boom") end } } }')


def test_have_and_missing(fc):
    fc.game(BagCount=lambda i: {2996: 0, 2320: 3}.get(i, 0),
            TotalCount=lambda i: {2996: 4, 2320: 3}.get(i, 0))
    assert dict(fc.ns.Counts.Have(2996)) == {"bags": 0, "bank": 4, "alts": 0}
    rows = list(fc.ns.Counts.Missing(fc.ns.Recipes.Get(2387), 2).values())
    assert [(r.need, r.have, r.short) for r in rows] == [(2, 0, 2), (2, 3, 0)]
    assert [r.item for r in rows] == [2996, 2320]


def test_missing_defaults_to_one_craft(fc):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0)
    rows = list(fc.ns.Counts.Missing(fc.ns.Recipes.Get(2387)).values())
    assert [(r.need, r.short) for r in rows] == [(1, 1), (1, 1)]


def test_counts_without_game(fc):
    fc.ns.Game = None
    assert dict(fc.ns.Counts.Have(2996)) == {"bags": 0, "bank": 0, "alts": 0}
    rows = list(fc.ns.Counts.Missing(fc.ns.Recipes.Get(2387), 1).values())
    assert [r.have for r in rows] == [0, 0]


def test_counts_game_functions_missing(fc):
    fc.ns.Game = fc.lua.table()
    assert dict(fc.ns.Counts.Have(2996)) == {"bags": 0, "bank": 0, "alts": 0}


def test_bank_never_negative(fc):
    fc.game(BagCount=lambda i: 5, TotalCount=lambda i: 2)
    assert dict(fc.ns.Counts.Have(2996)) == {"bags": 5, "bank": 0, "alts": 0}


def test_missing_without_recipe(fc):
    assert len(fc.ns.Counts.Missing(None, 1)) == 0


def test_prices_without_auctionator(fc):
    assert fc.ns.Prices.Available() is False
    assert fc.ns.Prices.Cost(2320) == (10, "vendor")
    assert fc.ns.Prices.Cost(2589) == (None, None)


def test_prices_with_auctionator_and_when_it_errors(fc):
    set_auc(fc, AUC_OK)
    assert fc.ns.Prices.Available() is True
    assert fc.ns.Prices.Cost(2589) == (150, "auction")
    assert fc.ns.Prices.Cost(2996) == (None, None)  # Auctionator raised: no error escapes


def test_vendor_price_wins_over_auction(fc):
    set_auc(fc, AUC_OK)
    assert fc.ns.Prices.Cost(2320) == (10, "vendor")


def test_auctionator_partly_defined(fc):
    P = fc.ns.Prices
    for src in ("Auctionator = {}", "Auctionator = { API = {} }",
                "Auctionator = { API = { v1 = {} } }", "Auctionator = 5",
                "Auctionator = { API = 5 }"):
        set_auc(fc, src)
        assert P.Available() is False
        assert P.Cost(2589) == (None, None)


def test_auctionator_non_number(fc):
    for ret in ('"12"', "{}", "true", "nil", "0/0"):
        set_auc(fc, 'Auctionator = { API = { v1 = { GetAuctionPriceByItemID = '
                    'function() return %s end } } }' % ret)
        assert fc.ns.Prices.Cost(2589) == (None, None)


def test_no_data(fc):
    fc.ns.Data = None
    assert fc.ns.Prices.Cost(2320) == (None, None)
    assert fc.ns.Prices.RecipeCost(None) is None


def test_recipe_cost(fc):
    R = fc.ns.Recipes.Get(2387)  # 2996 (no vendor) + 2320 (10c)
    cost, complete = fc.ns.Prices.RecipeCost(R)
    assert (cost, complete) == (10, False)
    set_auc(fc, 'Auctionator = { API = { v1 = { GetAuctionPriceByItemID = '
                'function(id, item) if item == 2996 then return 90 end end } } }')
    assert fc.ns.Prices.RecipeCost(R) == (100, True)


def test_recipe_cost_nothing_priced(fc):
    assert fc.ns.Prices.RecipeCost(fc.ns.Recipes.Get(2387)) == (10, False)
    fc.ns.Data.sources[2320].vendorPrice = None
    fc.ns.Data.sources[2320].vendors = None
    assert fc.ns.Prices.RecipeCost(fc.ns.Recipes.Get(2387)) is None


def test_format(fc):
    f = fc.ns.Prices.Format
    assert [f(12005), f(4500), f(8), f(10000)] == ["1g 20s 5c", "45s", "8c", "1g"]
    assert f(0) == "0c"
    assert f(None) == ""


def test_auctionator_price_of_zero_is_no_price(fc):
    set_auc(fc, 'Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return 0 end } } }')
    assert fc.ns.Prices.Cost(2589) == (None, None)


# Repair: the cheapest honest price --------------------------------------------------------------

def test_the_auction_wins_when_it_is_cheaper_than_the_vendor(fc):
    set_auc(fc, 'Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return 4 end } } }')
    assert fc.ns.Prices.Cost(2320) == (4, "auction")
    assert fc.ns.Prices.Vendor(2320) == 10, "the vendor's own price is still known"
    set_auc(fc, 'Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return 10 end } } }')
    assert fc.ns.Prices.Cost(2320) == (10, "vendor")


def test_a_vendor_price_above_the_gathered_value_does_not_set_the_estimate(fc):
    fc.lua.execute("""
        FCData.items[90001] = { name = "Pristine Leather", sell = 100 }
        FCData.sources[90001] = { vendorPrice = 50000, vendors = { { npc = 1 } }, skins = { { npc = 2, pct = 5 } } }""")
    assert fc.ns.Prices.Estimate(90001) == (400, "estimate")
    fc.lua.execute("FCData.sources[90001].skins = nil")
    assert fc.ns.Prices.Estimate(90001) == (50000, "vendor")


def test_a_known_auction_price_beats_the_guess_for_what_is_gathered(fc):
    """Without one, the guess keeps a dear seller from setting the price of a herb."""
    fc.lua.execute("""
        FCData.items[90001] = { name = "Herb", sell = 100 }
        FCData.sources[90001] = { nodes = { { obj = 1, pct = 100 } }, vendorPrice = 50000 }""")
    assert fc.ns.Prices.Estimate(90001) == (400, "estimate")
    set_auc(fc, 'Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return 9000 end } } }')
    assert fc.ns.Prices.Estimate(90001) == (9000, "auction"), "it could be sold for that"
    set_auc(fc, 'Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return 60 end } } }')
    assert fc.ns.Prices.Estimate(90001) == (60, "auction")


def test_goods_for_another_currency_have_no_gold_price(fc):
    fc.lua.execute("""FCData.sources[90002] = { currency = "Merchant's Favor", favor = 45,
        special = { { npc = 1, why = "for 45 Merchant's Favor" } } }""")
    assert fc.ns.Prices.Cost(90002) == (None, None) and fc.ns.Prices.Vendor(90002) is None


def test_a_dearer_seller_asks_his_own_price(fc):
    fc.lua.execute("""FCData.sources[90003] = { vendorPrice = 100,
        vendors = { { npc = 1, price = 90 }, { npc = 2, price = 500 }, { npc = 3 } } }""")
    P = fc.ns.Prices
    assert [P.Vendor(90003, n) for n in (1, 2, 3)] == [100, 500, 100]


def test_a_fraction_of_a_copper_is_not_nothing(fc):
    assert fc.ns.Prices.Format(0.05) == "under 1c" and fc.ns.Prices.Format(1.5) == "2c"
