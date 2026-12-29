import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IFilterValue } from "./IFilterValue.ts";
import type { IMemberFacts } from "./IMemberFacts.ts";
import { MemberFactsOf } from "./MemberFacts.ts";
import type { MemberKind } from "./MemberKind.ts";
import type { MemberOrder } from "./MemberOrder.ts";
import { FirstQuery } from "./MemberQuery.ts";
import { LamballArea } from "./TestGameLists.ts";
import { FilteredGame } from "./TestFilteredGame.ts";

/** The names of all members in the order. */
function NamesBy(facts: IMemberFacts, order: MemberOrder, isReversed: boolean): readonly string[] {
    return facts.MembersBy(order, isReversed).map(({ Name: name }) => name.replace("Key of ", ""));
}

/** Asserts how the members of the kind stand in the order, forward and the other way round. */
function AssertOrder(kind: MemberKind, order: MemberOrder, forward: readonly string[], reversed: readonly string[],
    code = "en"): void {
    const facts = MemberFactsOf(kind, FilteredGame, code);
    Assert.deepEqual([NamesBy(facts, order, false), NamesBy(facts, order, true)], [forward, reversed]);
}

/** The value of a filter without a picture. */
function Value(value: string, word: string | null = value): IFilterValue {
    return { Value: value, Word: word, Icon: null };
}

await test("characters stand by the Palpedia, and those without a place come last in both directions", () => {
    AssertOrder("characters", "Palpedia", ["PalC", "BOSS_PalC", "PalA", "HumanA", "HumanB9", "HumanB10"],
        ["PalA", "BOSS_PalC", "PalC", "HumanA", "HumanB9", "HumanB10"]);
});

await test("the game tells who has a place in the Palpedia, and not where a character stands", () => {
    const characters = FilteredGame.Characters.map(character =>
        ({ ...character, IsInPalpedia: character.Symbol !== "BOSS_PalC" }));
    const facts = MemberFactsOf("characters", { ...FilteredGame, Characters: characters }, "en");
    Assert.deepEqual(NamesBy(facts, "Palpedia", true),
        ["HumanB10", "HumanB9", "HumanA", "PalA", "PalC", "BOSS_PalC"]);
});

await test("equal names stand by the symbols, and a character without a name comes last in both directions", () => {
    AssertOrder("characters", "Name", ["PalA", "HumanB9", "HumanB10", "BOSS_PalC", "PalC", "HumanA"],
        ["BOSS_PalC", "PalC", "HumanB9", "HumanB10", "PalA", "HumanA"]);
});

await test("names stand by the rules of the language of the app", () => {
    AssertOrder("characters", "Name", ["HumanB9", "HumanB10", "PalA", "BOSS_PalC", "PalC", "HumanA"],
        ["BOSS_PalC", "PalC", "PalA", "HumanB9", "HumanB10", "HumanA"], "es-ES");
});

await test("characters of the same rarity stand by the Palpedia in both directions", () => {
    AssertOrder("characters", "Rarity", ["PalA", "HumanA", "HumanB9", "PalC", "BOSS_PalC", "HumanB10"],
        ["HumanB10", "PalC", "BOSS_PalC", "PalA", "HumanA", "HumanB9"]);
});

await test("areas stand by their names, in which a number counts by its value", () => {
    AssertOrder("areas", "Name", ["Cage", "Egg", "Field 9", "Field 10", LamballArea],
        [LamballArea, "Field 10", "Field 9", "Egg", "Cage"]);
});

await test("areas of the same lowest level stand by their names, and eggs come last in both directions", () => {
    AssertOrder("areas", "Level", [LamballArea, "Field 9", "Field 10", "Cage", "Egg"],
        ["Cage", "Field 9", "Field 10", LamballArea, "Egg"]);
});

await test("the first order is the default one, and one that the members do not have is an error", () => {
    (["areas", "characters"] as const).forEach(kind => {
        Assert.equal(MemberFactsOf(kind, FilteredGame, "en").Orders[0], FirstQuery(kind).Order);
    });
    Assert.throws(() => MemberFactsOf("areas", FilteredGame, "en").MembersBy("Rarity", false), /order Rarity/);
});

await test("the filters for characters offer what the game has, also a value that is new to the app", () => {
    Assert.deepEqual(MemberFactsOf("characters", FilteredGame, "en").Filters, [
        {
            Name: "Element", Heading: "Element type",
            Values: [{ Value: "Fire", Word: "Fire", Icon: "Fire.png" }, Value("Leaf", "Grass"), Value("Ghost")],
        },
        { Name: "Alpha", Heading: "Alpha Pal", Values: [{ Value: "Alpha", Word: "Alpha Pal", Icon: "Alpha.png" }] },
        { Name: "Nocturnal", Heading: null, Values: [{ Value: "Nocturnal", Word: null, Icon: "Night.png" }] },
        { Name: "Rarity", Heading: null, Values: [Value("1"), Value("3"), Value("20")] },
        {
            Name: "WorkSuitability", Heading: "Work",
            Values: [{ Value: "Watering", Word: "Watering", Icon: "Watering.png" }, Value("Mining"), Value("Haunting")],
        },
        { Name: "Selected", Heading: null, Values: [Value("Selected", null)] },
    ]);
});

await test("the filters for areas offer the ranges of their levels and the element types of their characters", () => {
    Assert.deepEqual(MemberFactsOf("areas", FilteredGame, "en").Filters, [
        { Name: "Level", Heading: null, Values: [Value("1\u201310"), Value("11\u201320"), Value("21\u201330")] },
        {
            Name: "Element", Heading: "Element type",
            Values: [{ Value: "Fire", Word: "Fire", Icon: "Fire.png" }, Value("Leaf", "Grass")],
        },
        { Name: "Selected", Heading: null, Values: [Value("Selected", null)] },
    ]);
});

await test("a filter without a value is not offered, and a game without words gives the names of its data", () => {
    const [human] = FilteredGame.Characters.filter(({ Symbol: symbol }) => symbol === "HumanB9");
    const facts = MemberFactsOf("characters",
        { ...FilteredGame, Characters: human === undefined ? [] : [human], Words: new Map() }, "en");
    Assert.deepEqual(facts.Filters.map(({ Name: name }) => name), ["Rarity", "WorkSuitability", "Selected"]);
    Assert.deepEqual(facts.Filters[1], { Name: "WorkSuitability", Heading: null, Values: [Value("Haunting")] });
    Assert.deepEqual(MemberFactsOf("areas", { ...FilteredGame, Areas: [] }, "en").Filters, []);
});