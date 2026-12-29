import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import { MembersIn } from "./GroupMembers.ts";
import { SettledGroups } from "./GroupState.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import { MemberFactsOf } from "./MemberFacts.ts";
import type { MemberKind } from "./MemberKind.ts";
import { ChangedQuery, FirstQuery, WithChoice } from "./MemberQuery.ts";
import { ChangingMembers, CountOf, MembersOn, ShownSwitchOf, WithMembers } from "./MemberSwitches.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import { ShownMembers } from "./ShownMembers.ts";
import { FilteredGame, LargeFilteredGame } from "./TestFilteredGame.ts";
import { LamballArea } from "./TestGameLists.ts";
import { NewRandomizer } from "./TestRandomizerStore.ts";

/** The milliseconds within which each step of the rules ends in a game as large as the real one. */
const _limit = 50;

/** How often the test of the speed does each step. The fastest time counts, because the machine can be busy. */
const _rounds = 7;

/** The settings with the small game loaded, whose Pals are on and whose humans are off. */
function Start(): IRandomizerCommands {
    const randomizer = NewRandomizer({ StartSheepBall: true, SpawnPals: true, SpawnAlphas: true, SpawnHumans: false,
        RandomizeField: true, RandomizeCages: true, RandomizeEggs: true });
    randomizer.UseGameLists(FilteredGame);
    return randomizer;
}

/** The names of the members of the small game that are on. */
function NamesOn(randomizer: IRandomizerCommands): readonly string[] {
    return [...MembersOn(MembersIn(FilteredGame), RandomizerSettings, randomizer.State.getState())];
}

/** The members of the small game that the element type finds. */
function ShownWith(kind: MemberKind, element: string): ReturnType<typeof ShownMembers> {
    const chosen = WithChoice(new Map(), "Element", element, "Included");
    return ShownMembers(MemberFactsOf(kind, FilteredGame, "en"),
        ChangedQuery(FirstQuery(kind), { Chosen: chosen }, new Set()));
}

/** Turns the members on or off as a click on each tile does. */
function ClickEach(randomizer: IRandomizerCommands, members: ReturnType<typeof ShownMembers>, isOn: boolean): void {
    members.forEach((names, group) => {
        names.forEach(name => {
            randomizer.ChangeMember({ Group: group, Name: name, IsOn: isOn });
        });
    });
}

/** Asserts that the change of the shown members gives the same settings as clicks, after these names were switched. */
function AssertSameAsClicks(switched: readonly string[], shown: ReturnType<typeof ShownMembers>, isOn: boolean): void {
    const randomizer = Start();
    const members = MembersIn(FilteredGame);
    members.forEach((names, group) => {
        const those = names.filter(name => switched.includes(name));
        ClickEach(randomizer, new Map([[group, those]]), group === "SpawnHumans");
    });
    const before = randomizer.State.getState();
    const changing = ChangingMembers(shown, RandomizerSettings, before, isOn);
    ClickEach(randomizer, changing, isOn);
    Assert.deepEqual(SettledGroups(RandomizerSettings, WithMembers(before, changing, isOn), members),
        randomizer.State.getState());
}

/** The fastest time of the step in milliseconds, which the report of the test tells and which has to be short. */
function Measure(context: TestContext, name: string, step: () => unknown): void {
    const times = Array.from(Array(_rounds).keys(), () => {
        const start = performance.now();
        step();
        return performance.now() - start;
    });
    const fastest = Math.min(...times);
    context.diagnostic(`${name}: ${times.map(time => time.toFixed(1)).join(", ")} ms`);
    Assert.ok(fastest < _limit, `${name} took ${String(fastest)} ms.`);
}

await test("the members that are on follow the groups and the single choices, without the area of Lamball", () => {
    const randomizer = Start();
    randomizer.ChangeMember({ Group: "SpawnPals", Name: "PalC", IsOn: false });
    randomizer.ChangeMember({ Group: "SpawnHumans", Name: "HumanA", IsOn: true });
    Assert.deepEqual(NamesOn(randomizer),
        ["Key of Cage", "Key of Egg", "Key of Field 9", "Key of Field 10", "PalA", "BOSS_PalC", "HumanA"]);
    randomizer.ChangeValue("StartSheepBall", false);
    Assert.equal(NamesOn(randomizer).includes(LamballArea), true);
});

await test("only the shown members with the other state change, in every group", () => {
    const randomizer = Start();
    randomizer.ChangeMember({ Group: "SpawnPals", Name: "PalC", IsOn: false });
    const shown = ShownWith("characters", "Fire");
    const changing = [true, false].map(isOn =>
        ChangingMembers(shown, RandomizerSettings, randomizer.State.getState(), isOn));
    Assert.deepEqual(changing.map(members => [...members]),
        [[["SpawnPals", ["PalC"]]], [["SpawnPals", ["PalA"]], ["SpawnAlphas", ["BOSS_PalC"]]]]);
    Assert.deepEqual(changing.map(CountOf), [1, 2]);
});

await test("the area that Lamball holds stays as it is and does not count", () => {
    const members = MembersIn({ ...FilteredGame, Characters: [] });
    const { State: state } = Start();
    const counts = [true, false].map(isOn =>
        CountOf(ChangingMembers(members, RandomizerSettings, state.getState(), isOn)));
    Assert.deepEqual(counts, [0, 4]);
});

await test("the switch for all shown members leaves out the disabled groups while others show", () => {
    const { State: state } = Start();
    const members = MembersIn({ ...FilteredGame, Areas: [] });
    const all = [...members.keys()];
    ([[[], "Mixed", true, 3], [["SpawnHumans"], "On", false, 3], [["SpawnPals", "SpawnAlphas"], "Off", true, 3],
        [all, "Mixed", true, 0]] as const).forEach(([disabled, shown, turnsOn, count]) => {
        const { State: shownState, TurnsOn: isTurningOn, Changing: changing } =
            ShownSwitchOf(members, new Set(disabled), RandomizerSettings, state.getState());
        Assert.deepEqual([shownState, isTurningOn, CountOf(changing)], [shown, turnsOn, count]);
    });
});

await test("turning the members on or off together has the result of a click on each of their tiles", () => {
    const lists = [ShownWith("characters", "Fire"), ShownWith("characters", "Ghost"), ShownWith("areas", "Fire"),
        MembersIn({ ...FilteredGame, Characters: [] }), MembersIn(FilteredGame)];
    [[], ["PalC"], ["PalA"], ["BOSS_PalC", "HumanA"], ["HumanB9", "HumanB10"], ["Key of Field 9"]].forEach(names => {
        lists.forEach(shown => {
            AssertSameAsClicks(names, shown, true);
            AssertSameAsClicks(names, shown, false);
        });
    });
});

await test("each step is fast in a game with 400 areas and 1,186 characters", context => {
    const lists = LargeFilteredGame();
    const members = MembersIn(lists);
    const state = NewRandomizer().State.getState();
    (["areas", "characters"] as const).forEach(kind => {
        const facts = MemberFactsOf(kind, lists, "en");
        const included = WithChoice(new Map(), "Element", "Fire", "Included");
        const chosen = WithChoice(WithChoice(included, "Selected", "Selected", "Included"), "Element", "Ghost",
            "Excluded");
        const query = ChangedQuery(FirstQuery(kind), { Chosen: chosen, SearchText: "made-up", IsReversed: true },
            MembersOn(members, RandomizerSettings, state));
        const shown = ShownMembers(facts, query);
        Assert.ok(CountOf(shown) > 0);
        Measure(context, `The facts of the ${kind}`, () => MemberFactsOf(kind, lists, "en"));
        Measure(context, `The members that are on, for the ${kind}`, () =>
            MembersOn(members, RandomizerSettings, state));
        Measure(context, `The shown ${kind}`, () => ShownMembers(facts, query));
        Measure(context, `The switch for the shown ${kind}`, () =>
            ShownSwitchOf(shown, new Set(), RandomizerSettings, state));
        Measure(context, `The change of the ${kind}`, () => {
            const changing = ChangingMembers(shown, RandomizerSettings, state, false);
            return SettledGroups(RandomizerSettings, WithMembers(state, changing, false), members);
        });
    });
});