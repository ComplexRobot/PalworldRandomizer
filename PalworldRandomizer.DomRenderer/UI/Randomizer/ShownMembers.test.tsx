import Assert from "node:assert/strict";
import { test } from "node:test";
import type { ChosenValues } from "./ChosenValues.ts";
import type { FilterChoice } from "./FilterChoice.ts";
import type { FilterName } from "./FilterName.ts";
import type { IMemberQuery } from "./IMemberQuery.ts";
import { MemberFactsOf } from "./MemberFacts.ts";
import type { MemberKind } from "./MemberKind.ts";
import { ChangedQuery, FirstQuery, WithChoice } from "./MemberQuery.ts";
import { ActiveFiltersOf, IsFiltering, ShownMembers } from "./ShownMembers.ts";
import { FilteredGame, WithoutKeyPrefix } from "./TestFilteredGame.ts";
import { LamballArea } from "./TestGameLists.ts";

/** The first range of levels that the filter offers. */
const _lowLevels = "1\u201310";

/** The second range. */
const _middleLevels = "11\u201320";

/** The third range. */
const _highLevels = "21\u201330";

/** Values that a test chooses in the filters, to be included when it does not say otherwise. */
type TestValues = readonly (readonly [FilterName, string, FilterChoice?])[];

/** The query with the chosen values and the text in the search box, while the members of these names are on. */
function QueryWith(kind: MemberKind, values: TestValues, searchText = "", on: readonly string[] = []): IMemberQuery {
    const first = FirstQuery(kind);
    const chosen = values.reduce((before, [filter, value, choice = "Included"]) =>
        WithChoice(before, filter, value, choice), first.Chosen);
    return ChangedQuery(first, { Chosen: chosen, SearchText: searchText }, new Set(on));
}

/** The names of the members of FilteredGame that show, those of one group after those of another. */
function Shown(kind: MemberKind, query: IMemberQuery, code = "en"): readonly string[] {
    const shown = ShownMembers(MemberFactsOf(kind, FilteredGame, code), query);
    return [...shown.values()].flat().map(WithoutKeyPrefix);
}

/** Each active filter for the characters of FilteredGame with the word of its value. */
function ActiveWords(chosen: ChosenValues): readonly (readonly [FilterName, string | null])[] {
    return ActiveFiltersOf(MemberFactsOf("characters", FilteredGame, "en"), chosen)
        .map(({ Filter: filter, Value: value }) => [filter, value.Word] as const);
}

await test("without a filter, every group shows its members in the order that the user chose", () => {
    const facts = MemberFactsOf("characters", FilteredGame, "en");
    const query = ChangedQuery(FirstQuery("characters"), { Order: "Name", IsReversed: true }, new Set());
    Assert.deepEqual([...ShownMembers(facts, query)], [
        ["SpawnAlphas", ["BOSS_PalC"]], ["SpawnPals", ["PalC", "PalA"]],
        ["SpawnHumans", ["HumanB9", "HumanB10", "HumanA"]],
    ]);
    Assert.equal(IsFiltering(facts, query), false);
});

await test("each filter for characters finds those with the value", () => {
    ([
        [["Element", "Leaf"], ["PalA"]],
        [["Element", "Fire"], ["PalC", "PalA", "BOSS_PalC"]],
        [["Alpha", "Alpha"], ["BOSS_PalC"]],
        [["Nocturnal", "Nocturnal"], ["PalC", "BOSS_PalC"]],
        [["Rarity", "20"], ["HumanB10"]],
        [["WorkSuitability", "Haunting"], ["HumanB9"]],
    ] as const).forEach(([value, names]) => {
        Assert.deepEqual(Shown("characters", QueryWith("characters", [value])), names);
    });
});

await test("each filter for areas finds those with the value, and eggs have no level", () => {
    ([
        [["Level", _lowLevels], ["Field 9", "Field 10", "Meadow"]],
        [["Level", _middleLevels], ["Cage", "Field 10"]],
        [["Level", _highLevels], ["Cage"]],
        [["Element", "Leaf"], ["Egg", "Field 9"]],
        [["Element", "Fire"], ["Egg", "Field 9", "Field 10"]],
    ] as const).forEach(([value, names]) => {
        const shown = Shown("areas", QueryWith("areas", [value]));
        Assert.deepEqual(shown.map(name => name === LamballArea ? "Meadow" : name), names);
    });
});

await test("an area has only the ranges in which one of its levels lies, also when others lie below and above", () => {
    const [area] = FilteredGame.Areas;
    Assert.ok(area !== undefined);
    const areas = { Low: [[1, 2]], Middle: [[14, 15]], Both: [[3, 4], [8, 8], [21, 22]] } as const;
    const facts = MemberFactsOf("areas", {
        ...FilteredGame,
        Areas: Object.entries(areas).map(([name, levels]) => ({ ...area, Key: name, Name: name, Levels: levels })),
    }, "en");
    ([
        [["Level", _lowLevels], ["Both", "Low"]],
        [["Level", _middleLevels], ["Middle"]],
        [["Level", _highLevels], ["Both"]],
        [["Level", _middleLevels, "Excluded"], ["Both", "Low"]],
    ] as const).forEach(([value, names]) => {
        Assert.deepEqual([...ShownMembers(facts, QueryWith("areas", [value])).values()].flat(), names);
    });
});

await test("one value of a filter is enough, and each filter and the search have to match", () => {
    const elements: TestValues = [["Element", "Leaf"], ["Element", "Ghost"]];
    Assert.deepEqual(Shown("characters", QueryWith("characters", elements)), ["PalA", "HumanB10"]);
    Assert.deepEqual(Shown("characters", QueryWith("characters", [...elements, ["Rarity", "1"]])), ["PalA"]);
    Assert.deepEqual(Shown("characters", QueryWith("characters", [["Element", "Fire"]], " ZEB ")),
        ["PalC", "BOSS_PalC"]);
    Assert.deepEqual(Shown("characters", QueryWith("characters", elements, "zebra")), []);
});

await test("a member with an excluded value never shows, and without an included one all others do", () => {
    const people = ["HumanA", "HumanB9", "HumanB10"];
    ([
        [[["Element", "Fire", "Excluded"]], people],
        [[["Element", "Leaf", "Excluded"]], ["PalC", "BOSS_PalC", ...people]],
        [[["Element", "Leaf", "Excluded"], ["Rarity", "1", "Excluded"]], ["PalC", "BOSS_PalC", "HumanB10"]],
        [[["Element", "Leaf"], ["Element", "Fire", "Excluded"]], []],
        [[["Element", "Fire"], ["Element", "Leaf", "Excluded"]], ["PalC", "BOSS_PalC"]],
        [[["WorkSuitability", "Mining"], ["Alpha", "Alpha", "Excluded"]], ["PalC", "PalA"]],
        [[["Nocturnal", "Nocturnal", "Excluded"]], ["PalA", ...people]],
    ] as const).forEach(([values, names]) => {
        Assert.deepEqual(Shown("characters", QueryWith("characters", values)), names);
    });
    Assert.deepEqual(Shown("areas", QueryWith("areas", [["Level", _lowLevels, "Excluded"]])), ["Cage", "Egg"]);
});

await test("the search finds an area by its name, and by the name and the symbol of a character there", () => {
    ([["field", ["Field 9", "Field 10"]], ["ZEBRA", ["Field 10"]], ["humanb", ["Cage"]], ["mia", ["Cage"]],
        ["boss_", []]] as const).forEach(([text, names]) => {
        Assert.deepEqual(Shown("areas", QueryWith("areas", [], text)), names);
    });
    Assert.deepEqual(Shown("areas", QueryWith("areas", [], "nube"), "es-ES"), ["Egg", "Field 9"]);
});

await test("the filter for the selected members goes by the last change of the query", () => {
    const before = QueryWith("characters", [["Selected", "Selected"]], "", ["PalA", "HumanA"]);
    Assert.deepEqual(Shown("characters", before), ["PalA", "HumanA"]);
    const after = ChangedQuery(before, { IsReversed: true }, new Set(["HumanA", "PalC"]));
    Assert.deepEqual(Shown("characters", after), ["PalC", "HumanA"]);
    const off = QueryWith("characters", [["Selected", "Selected", "Excluded"], ["Rarity", "1"]], "", ["PalA"]);
    Assert.deepEqual(Shown("characters", off), ["HumanA", "HumanB9"]);
});

await test("the active filters stand as the page offers them, and a value of another game filters nothing", () => {
    const facts = MemberFactsOf("characters", FilteredGame, "en");
    const { Chosen: chosen } = QueryWith("characters",
        [["Rarity", "3"], ["Element", "Leaf"], ["Element", "Fire"], ["Element", "Gone"]]);
    Assert.deepEqual(ActiveWords(chosen), [["Element", "Fire"], ["Element", "Grass"], ["Rarity", "3"]]);
    const fewer = WithChoice(WithChoice(chosen, "Element", "Leaf", null), "Rarity", "3", null);
    Assert.deepEqual(ActiveWords(fewer), [["Element", "Fire"]]);
    const gone = WithChoice(fewer, "Element", "Fire", null);
    Assert.deepEqual([...gone], [["Element", new Map([["Gone", "Included"]])]]);
    const query = QueryWith("characters", [["Element", "Gone"]]);
    Assert.equal(IsFiltering(facts, query), false);
    Assert.equal(Shown("characters", query).length, FilteredGame.Characters.length);
    Assert.equal(WithChoice(gone, "Element", "Gone", null).size, 0);
    Assert.equal(IsFiltering(facts, QueryWith("characters", [], " p ")), true);
    Assert.equal(IsFiltering(facts, QueryWith("characters", [], "  ")), false);
});