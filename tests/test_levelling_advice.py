"""What the levelling path and the panel beside the profession window tell a player, on the real
data pack and through the real UI code (skipped when the pack is absent).

Found by playing it through in the test harness (2026-12-21): the panel changed its mind partway
through a batch, sent cooks to a trainer for a rank only a book teaches, told alchemists to make 43
transmutes in a row, sat on the game's own tabs, and stayed beside other people's windows."""
from pathlib import Path

import pytest

from letters import cut_off, unfold, use_real_widths

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "ForeverCompendium_Data"
CRAFTS = (129, 164, 165, 171, 185, 197, 202, 333)

pytestmark = pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(),
                                reason="ForeverCompendium_Data is absent")


class Player:
    """A character at a profession window. craft() plays the game's part of a click on Craft: one
    craft at a time, each using up materials and giving a point while the recipe is certain to."""

    def __init__(self, fc, level=60, faction="A"):
        self.fc, self.lua, self.level, self.faction = fc, fc.lua, level, faction
        fc.load_all()
        self.g = fc.lua.globals()

        def load():
            for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
                if line.strip().endswith(".lua"):
                    fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
        self.g.UIStub.onLoadData = load
        self.skills, self.known, self.bags = {}, set(), {}
        self.ns = fc.ns
        fc.game(Professions=lambda: self.lua.table(*[
                    self.lua.table(skillLine=n, name=nm, skill=s, max=m) for n, (nm, s, m) in self.skills.items()]),
                KnowsSpell=lambda s: s in self.known, BagCount=lambda i: self.bags.get(i, 0),
                TotalCount=lambda i: self.bags.get(i, 0), AltCount=lambda i: 0,
                Level=lambda: self.level, Faction=lambda: self.faction)
        fc.ns.UI.EnsureData()

    def trainable(self, line, skill):
        """The recipes a trainer teaches any character at this skill (specialists' recipes aside)."""
        for r in self.ns.Recipes.ForProfession(line).values():
            how = list(r.how.values()) if r.how else []
            if ("auto" in how or "trainer" in how) and r.learn and r.learn <= skill and not r.spec:
                yield r

    def learn(self, line, skill, cap=None):
        """Has the profession at this skill and everything a trainer teaches up to it."""
        cap = cap or next(c for c in (75, 150, 225, 300) if skill < c)
        self.skills[line] = (self.ns.Data.professions[line].name, skill, cap)
        self.known |= {r.spell for r in self.trainable(line, skill)}

    def fire(self, *events):
        self.g.WowStub.HoldTimers()
        for e in events:
            self.g.WowStub.Fire(e)
        self.g.WowStub.RunTimers()

    def open(self, line):
        self.g.UIStub.openProfession = line
        self.fire("TRADE_SKILL_SHOW")
        return unfold(self.panel)

    @property
    def panel(self):
        return self.g.ForeverCompendiumHelper

    @property
    def now(self):
        return self.panel.view.now

    def reads(self):
        """What the panel shows, read from the top down and left to right, as one string."""
        self.lua.execute("""
            Seen = {}
            local function walk(w)
                for _, c in ipairs(w.stubChildren or {}) do
                    if c:IsVisible() then
                        if c.kind == "FontString" and (c.text or "") ~= "" then
                            Seen[#Seen + 1] = { top = c:GetTop() or 0, left = c:GetLeft() or 0, text = c.text }
                        end
                        walk(c)
                    end
                end
            end
            walk(ForeverCompendiumHelper)""")
        rows = {}
        for t in self.g.Seen.values():
            rows.setdefault(round(t.top), []).append((t.left, t.text))
        rows = ["".join(text for _, text in sorted(rows[top])) for top in sorted(rows, reverse=True)]
        return " ".join(" ".join(rows).split())

    def name(self, spell):
        return self.ns.Recipes.Get(spell).name

    def craft(self):
        """Click Craft and let the game work through the batch: (asked for, made)."""
        calls = lambda: list(self.g.UIStub.tradeCalls.values())
        before = len(calls())
        b = self.panel.card.main
        b.Click(b)
        name, spell, count = calls()[before].split()
        assert name == "CraftRecipe"
        rec, count, made = self.ns.Recipes.Get(int(spell)), int(count), 0
        mats = list(rec.mats.values())
        while made < count:
            for item, n in zip(mats[::2], mats[1::2]):
                self.bags[item] -= n
            made += 1
            nm, s, cap = self.skills[rec.skillLine]
            if self.ns.Recipes.Chance(rec, s) >= 1 and s < cap:
                self.skills[rec.skillLine] = (nm, s + 1, cap)
            self.fire("SKILL_LINES_CHANGED", "BAG_UPDATE_DELAYED")
            if "StopRecipeRepeat" in calls()[before:]:
                break
        return count, made


# The recipe it names stays the advice until the skill it names ------------------------------------

@pytest.mark.parametrize("line, skill", [(197, 1), (164, 25), (165, 1), (171, 1), (185, 1), (202, 50), (129, 1)])
def test_the_batch_the_button_promises_is_made_in_full(fc, line, skill):
    p = Player(fc, level=max(5, skill // 3))
    p.learn(line, skill)
    p.open(line)
    mats = list(p.ns.Recipes.Get(p.now.spell).mats.values())
    for item, n in zip(mats[::2], mats[1::2]):
        p.bags[item] = n * p.now.crafts
    p.fire("BAG_UPDATE_DELAYED")
    promised = p.now.text
    asked, made = p.craft()
    assert asked > 0 and made == asked, f"{promised}: stopped after {made} of {asked}; now {p.now.text}"


@pytest.mark.parametrize("line", CRAFTS)
def test_the_recipe_stays_until_the_skill_it_named(fc, line):
    """Followed from skill 1, learning a recipe when told to."""
    p = Player(fc)
    p.learn(line, 1, 300)
    p.open(line)
    changed, held = [], None
    for skill in range(1, 300, 3):
        p.skills[line] = (p.skills[line][0], skill, 300)
        p.fire("SKILL_LINES_CHANGED")
        if p.now.kind != "craft":
            break
        if held and p.now.spell != held.spell and skill < held.to:
            changed.append(f"at {skill}: {held.name} (said until {held.to}) became {p.now.name}")
        p.known.add(p.now.spell)
        p.fire("NEW_RECIPE_LEARNED")
        held = p.now
    assert not changed, f"{len(changed)} times: " + "; ".join(changed)


# Only what this character can make again and again -------------------------------------------------

@pytest.mark.parametrize("faction", ["A", "H"])
def test_no_step_is_a_recipe_this_character_could_not_level_with(fc, faction):
    """For a new character without a specialisation, over the whole path of every profession."""
    p = Player(fc, faction=faction)
    cost = p.lua.eval("function(ns) return function(i) return ns.Prices.Estimate(i, 60) end end")(p.ns)
    bad = []
    for line in CRAFTS:
        for s in p.ns.Path.Build(line, 1, 300, p.lua.table(), cost, 75, None, faction).values():
            r = s.spell and p.ns.Recipes.Get(s.spell)
            if r and (r.spec or r.cooldown or r.noSkill or r.unlisted or r.side not in (None, faction)
                      or r.name.startswith("Transmute") or r.name == "Mooncloth"):
                bad.append((line, r.name))
    assert not bad, bad


@pytest.mark.parametrize("line, skill, extra", [(171, 225, ()), (171, 230, ()), (197, 250, (18560,))])
def test_nobody_is_told_to_make_a_transmute_or_mooncloth_dozens_of_times(fc, line, skill, extra):
    p = Player(fc, level=50)
    p.learn(line, skill)
    p.known |= set(extra)
    p.open(line)
    assert "Transmute" not in p.now.text and "Mooncloth" not in p.now.text, p.now.text


# Where the trainer has nothing left ----------------------------------------------------------------

@pytest.mark.parametrize("line, skill", [(129, 180), (164, 272), (165, 260), (185, 260), (197, 240), (202, 280),
                                         (333, 290)])
def test_a_player_the_trainer_has_nothing_for_is_told_what_to_get_instead(fc, line, skill):
    p = Player(fc)
    p.learn(line, skill)
    p.open(line)
    if p.now.kind == "craft":
        return          # a recipe above their skill came with the set: still something to make
    shown = p.reads()
    assert "nothing you know gives skill" not in shown
    assert "Your trainer has nothing more here. Learn " in shown, shown
    best = p.ns.Recipes.Get(p.now.spell)
    assert best.spell not in p.known and best.learn <= skill
    assert p.ns.Recipes.Colour(best, skill) in ("orange", "yellow")
    assert not {"trainer", "auto"} & set(best.how.values()), best.name
    green = [r for r in p.ns.Recipes.ForProfession(line).values()
             if r.spell in p.known and p.ns.Recipes.Chance(r, skill) > 0]
    assert not green or "% chance of a skill point each time." in shown, shown


def test_a_first_aider_at_180_reads_about_the_manual_and_the_bandage_they_know(fc):
    p = Player(fc)
    p.learn(129, 180)
    p.open(129)
    shown = p.reads()
    assert "Learn Heavy Silk Bandage Manual: Heavy Silk Bandage" in shown and "Sold by " in shown, shown
    assert "Or make Silk Bandage: 50% chance of a skill point each time." in shown, shown
    main = p.panel.card.main
    assert main.IsShown(main) and p.now.action.kind == "map", "nothing to craft: the button shows who sells it"


# Reading it on the narrow panel --------------------------------------------------------------------

def test_learn_it_first_says_where_on_the_panel(fc):
    p = Player(fc, level=16)
    use_real_widths(p.lua)
    p.learn(164, 24)
    p.skills[164] = ("Blacksmithing", 25, 75)
    p.g.UIStub.bestMap = 1429
    p.open(164)
    assert p.now.unknown
    assert "Learn it first: Trainer, skill 25" in p.reads(), p.reads()
    assert cut_off(p.lua, p.panel) == []
    links = [(x.page, x.id) for x in p.now.lines[1].values() if x.page]
    assert {page for page, _ in links} == {"npc", "zone"}, "the trainer and the zone open their pages"
    assert links[0][1] in list(p.ns.Data.trainers[164].values())


@pytest.mark.parametrize("line", CRAFTS)
def test_nothing_on_the_panel_is_cut_off(fc, line):
    p = Player(fc, level=16)
    use_real_widths(p.lua)
    for skill, cap in ((25, 75), (75, 75), (110, 150), (150, 150), (225, 225), (260, 300)):
        p.known = set()
        p.learn(line, max(1, skill - 10), cap)          # behind on training: some steps to learn first
        p.skills[line] = (p.skills[line][0], skill, cap)
        for each in (0, 500):                           # with empty bags the panel says where to get it all
            p.bags = {i: each for i in p.ns.Data.usedIn}
            p.open(line)
            assert cut_off(p.lua, p.panel) == [], f"at {skill} with {each} of each: {p.reads()}"
            p.fire("TRADE_SKILL_CLOSE")


# Prices ----------------------------------------------------------------------------------------------

AUCTION = """
    Ask, Watchers = {}, {}
    Auctionator = { API = { v1 = {
        GetAuctionPriceByItemID = function(_, id) return Ask[id] end,
        RegisterForDBUpdate = function(_, fn) Watchers[#Watchers + 1] = fn end } } }"""


def alchemist(fc, skill, watch):
    p = Player(fc, level=25)
    p.lua.execute(AUCTION)
    if watch:
        p.g.WowStub.Fire("PLAYER_LOGIN")
    p.learn(171, skill)
    p.open(171)
    return p, p.now.spell


def dearer(p, spell):
    """Every material of this recipe now costs twenty times what it did (vendor goods keep their price)."""
    value = p.lua.eval("function(ns) return function(i) return (ns.Prices.Estimate(i, 25)) or 100 end end")(p.ns)
    for item in list(p.ns.Recipes.Get(spell).mats.values())[::2]:
        p.g.Ask[item] = 20 * value(item)


def test_a_finished_auction_scan_changes_the_open_panel_and_page(fc):
    p, before = alchemist(fc, 120, watch=True)
    p.ns.UI.Open("profession", 171)
    page = lambda: " ".join(p.g.UIStub.Texts(p.ns.UI.PageFrame("profession")).values())
    assert p.name(before) in page()
    dearer(p, before)
    p.g.WowStub.HoldTimers()
    for fn in p.g.Watchers.values():
        fn()
    p.g.WowStub.RunTimers()
    assert p.now.spell != before, "the herb costs twenty times more: another recipe is cheaper"
    assert p.name(p.now.spell) in page() and p.name(before) not in page().split("SHOPPING")[0].split("Make")[1]


@pytest.mark.parametrize("skill", [95, 120])
def test_opening_the_profession_window_looks_at_the_prices_again(fc, skill):
    p, before = alchemist(fc, skill, watch=False)
    p.fire("TRADE_SKILL_CLOSE")
    dearer(p, before)
    p.open(171)
    assert p.now.spell != before


def test_the_same_prices_do_not_change_the_recipe_in_hand(fc):
    """Opening the window again halfway through a step, with nothing new at the auction house."""
    p, before = alchemist(fc, 95, watch=False)
    until = p.now.to
    for skill in range(97, until, 6):
        p.fire("TRADE_SKILL_CLOSE")
        p.skills[171] = ("Alchemy", skill, 150)
        p.open(171)
        assert (p.now.spell, p.now.to) == (before, until), skill


# Whose window it is ------------------------------------------------------------------------------------

@pytest.mark.parametrize("asked", ["IsTradeSkillLinked", "IsTradeSkillGuild", "IsNPCCrafting"])
def test_the_panel_stays_away_from_other_peoples_windows(fc, asked):
    p = Player(fc, level=10)
    p.learn(197, 30)
    p.bags = {i: 500 for i in p.ns.Data.usedIn}
    p.lua.execute(f"C_TradeSkillUI.{asked} = function() return Foreign, 'Someone' end")
    p.g.Foreign = True
    p.open(197)
    assert p.panel is None or not p.panel.IsShown(p.panel)
    assert p.ns.Game.OpenProfession() is None
    p.g.Foreign = False
    p.open(197)
    assert p.panel.IsShown(p.panel), "their own window"


# In front, once ------------------------------------------------------------------------------------------

def test_a_bag_update_does_not_put_the_panel_back_on_top(fc):
    p = Player(fc, level=10)
    p.learn(197, 30)
    p.lua.execute("Raises = 0; getmetatable(UIParent).__index.Raise = function() Raises = Raises + 1 end")
    p.open(197)
    raised = p.g.Raises
    assert raised >= 1, "in front when it appears"
    p.fire("BAG_UPDATE_DELAYED")
    p.fire("NEW_RECIPE_LEARNED")
    assert p.g.Raises == raised
    p.fire("TRADE_SKILL_CLOSE")
    p.open(197)
    assert p.g.Raises > raised, "in front again the next time it appears"
