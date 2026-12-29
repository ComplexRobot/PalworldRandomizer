import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IGameLists } from "../Host/IGameLists.js";
import { Fail, MemoryStorage, WaitForStorage } from "../Settings/TestSettings.ts";
import type { ChangedMembers } from "./ChangedMembers.ts";
import { MembersIn } from "./GroupMembers.ts";
import { DisabledNow, GroupStateOf } from "./GroupState.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import { IsMemberOn } from "./MemberRules.ts";
import { RandomizerCommands } from "./RandomizerCommands.ts";
import { RandomizerRules } from "./RandomizerRules.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import { ReadRandomizer } from "./ReadRandomizer.ts";
import type { SettingValues } from "./SettingValues.ts";
import { LamballArea, LargeGame, SmallGame } from "./TestGameLists.ts";
import { ValuesWith } from "./TestRandomizerValues.ts";

/** Wrong forms of the changed members in a file, the good ones that stay, and what the error tells of the others. */
const _wrong: readonly (readonly [object | number | null, ChangedMembers, string])[] = [
    [5, {}, "ChangedMembers 5"],
    [null, {}, "ChangedMembers null"],
    [["PalA"], {}, "ChangedMembers [\"PalA\"]"],
    [{ SpawnPals: "PalA", RandomizeCages: ["Cage:A"] }, { RandomizeCages: ["Cage:A"] },
        "ChangedMembers SpawnPals \"PalA\""],
    [{ SpawnPals: ["PalA", 7, "PalA"] }, { SpawnPals: ["PalA"] }, "ChangedMembers SpawnPals [\"PalA\",7,\"PalA\"]"],
];

/** The milliseconds within which a click shows its result. */
const _clickLimit = 100;

/**
 * How often the test of the speed clicks on a member, and on a group. The fastest click counts, because the machine can
 * be busy with others.
 */
const _clicks = 5;

/** Starts the settings with the storage of the texts and the lists of the game. Each error joins the list. */
async function Start(texts: string[], lists: IGameLists | null = SmallGame,
    errors: string[] = []): Promise<IRandomizerCommands> {
    const rules = RandomizerRules();
    const storage = MemoryStorage(texts);
    const state = await ReadRandomizer(rules, storage, null, error => errors.push(error.message));
    const randomizer = new RandomizerCommands(state, storage, rules, { Fail, Succeed: () => undefined });
    randomizer.UseGameLists(lists);
    return randomizer;
}

/** The text of a file with the changes of the default values and with the changed members. */
function TextWith(changes: SettingValues, changed: unknown, isRestored = true): string {
    return JSON.stringify({ AutoRestore: isRestored, Values: ValuesWith(changes), ChangedMembers: changed });
}

/** The switch of the group and all changed members. */
function ChoicesIn(state: IRandomizerState, group: string): readonly unknown[] {
    return [state.Values[group], state.ChangedMembers];
}

/** Whether each of these members of the group is on. */
function AreOn(state: IRandomizerState, group: string, names: readonly string[]): readonly boolean[] {
    const changed = new Set(state.ChangedMembers[group]);
    return names.map(name => IsMemberOn(state.Values[group] === true, changed, name));
}

/** Turns the members of the group on or off, one after the other. */
function Turn(randomizer: IRandomizerCommands, group: string, names: readonly string[], isOn: boolean): void {
    names.forEach(name => {
        randomizer.ChangeMember({ Group: group, Name: name, IsOn: isOn });
    });
}

await test("a click on a member changes and saves this member alone, and the next start brings it back", async () => {
    const texts: string[] = [];
    const randomizer = await Start(texts);
    Turn(randomizer, "SpawnPals", ["PalA"], false);
    Turn(randomizer, "SpawnAdditionalSymbols", ["OtherB"], true);
    const state = randomizer.State.getState();
    Assert.deepEqual(state, { AutoRestore: true, Values: ValuesWith({}),
        ChangedMembers: { SpawnPals: ["PalA"], SpawnAdditionalSymbols: ["OtherB"] } });
    Assert.deepEqual(AreOn(state, "SpawnPals", ["PalA", "PalB"]), [false, true]);
    Assert.deepEqual(AreOn(state, "SpawnAdditionalSymbols", ["OtherA", "OtherB"]), [false, true]);
    await WaitForStorage();
    Assert.deepEqual(JSON.parse(texts.at(-1) ?? ""), state);
    Assert.deepEqual((await Start(texts, null)).State.getState(), state);
});

await test("a change of several members saves the same as a click on each of them, but in one step", async () => {
    const members = new Map([["SpawnPals", ["PalA", "PalB"]], ["SpawnAdditionalSymbols", ["OtherB"]]]);

    for (const isOn of [true, false]) {
        const [single, together]: [string[], string[]] = [[], []];
        const [clicked, changed] = [await Start(single), await Start(together)];
        members.forEach((names, group) => {
            Turn(clicked, group, names, isOn);
        });
        await WaitForStorage();
        const steps: unknown[] = [];
        changed.State.subscribe(state => steps.push(state));
        changed.ChangeMembers(members, isOn);
        await WaitForStorage();
        Assert.deepEqual([steps.length, together.length], [1, 1]);
        Assert.equal(together[0], single.at(-1));
    }
});

await test("a member that has the state already saves nothing", async () => {
    const texts = [TextWith({}, { SpawnPals: ["PalA", "Gone"] })];
    const randomizer = await Start(texts);
    Turn(randomizer, "SpawnPals", ["PalA"], false);
    Turn(randomizer, "SpawnPals", ["PalB"], true);
    await WaitForStorage();
    Assert.equal(texts.length, 1);
});

await test("Auto-Restore Settings decides about the changed members as it does about the values", async () => {
    const texts = [TextWith({}, { SpawnPals: ["PalA"] }, false)];
    const randomizer = await Start(texts);
    Assert.deepEqual(randomizer.State.getState().ChangedMembers, {});
    Turn(randomizer, "RandomizeCages", ["Cage:A"], false);
    randomizer.ChooseAutoRestore(true);
    await WaitForStorage();
    Assert.deepEqual((await Start(texts)).State.getState().ChangedMembers, { RandomizeCages: ["Cage:A"] });
});

await test("a click on a group sets all members and drops its changed ones, also before the game loads", async () => {
    for (const [lists, isOn] of [[SmallGame, true], [SmallGame, false], [null, true], [null, false]] as const) {
        const texts = [TextWith({}, { SpawnPals: ["PalA", "Gone"], RandomizeCages: ["Cage:A"] })];
        const randomizer = await Start(texts, lists);
        randomizer.ChangeValue("SpawnPals", isOn);
        await WaitForStorage();
        Assert.deepEqual(ChoicesIn(randomizer.State.getState(), "SpawnPals"), [isOn, { RandomizeCages: ["Cage:A"] }]);
        Assert.deepEqual((await Start(texts)).State.getState(), randomizer.State.getState());
    }
});

await test("a click on the switch of a group turns all members on, unless all of them are on", async () => {
    for (const lists of [SmallGame, null]) {
        const randomizer = await Start([TextWith({}, { RandomizeCages: ["Cage:A"] })], lists);
        const seen = [1, 2, 3].map(() => {
            randomizer.SwitchGroup("RandomizeCages");
            return ChoicesIn(randomizer.State.getState(), "RandomizeCages");
        });
        Assert.deepEqual(seen, [[true, {}], [false, {}], [true, {}]]);
    }
});

await test("the switch of a group takes the state that all of its members have", async () => {
    const randomizer = await Start([]);
    const seen = [false, true].flatMap(isOn => ["Cage:A", "Cage:B"].map(name => {
        Turn(randomizer, "RandomizeCages", [name], isOn);
        return ChoicesIn(randomizer.State.getState(), "RandomizeCages");
    }));
    const changed: ChangedMembers = { RandomizeCages: ["Cage:A"] };
    Assert.deepEqual(seen, [[true, changed], [false, {}], [false, changed], [true, {}]]);
});

await test("a name that the game lacks stays through clicks on members and keeps its state", async () => {
    const randomizer = await Start([TextWith({}, { RandomizeCages: ["Gone", "Cage:A"] })]);
    Assert.deepEqual(randomizer.State.getState().ChangedMembers, { RandomizeCages: ["Gone", "Cage:A"] });
    Turn(randomizer, "RandomizeCages", ["Cage:A"], true);
    Assert.deepEqual(ChoicesIn(randomizer.State.getState(), "RandomizeCages"), [true, { RandomizeCages: ["Gone"] }]);
    Turn(randomizer, "RandomizeCages", ["Cage:A", "Cage:B"], false);
    const state = randomizer.State.getState();
    Assert.deepEqual(ChoicesIn(state, "RandomizeCages"), [false, {}]);
    Assert.deepEqual(AreOn(state, "RandomizeCages", ["Gone"]), [false]);
});

await test("the area of Lamball At Start keeps its own state while the others of its group agree", async () => {
    const fields = ["FieldA", "FieldB"];
    const expected = [false, { RandomizeField: [LamballArea] }];
    const first = await Start([]);
    Turn(first, "RandomizeField", fields, false);
    Assert.deepEqual(ChoicesIn(first.State.getState(), "RandomizeField"), expected);
    const second = await Start([TextWith({ StartSheepBall: false }, { RandomizeField: fields })]);
    Assert.deepEqual(ChoicesIn(second.State.getState(), "RandomizeField"), [true, { RandomizeField: fields }]);
    second.ChangeValue("StartSheepBall", true);
    Assert.deepEqual(ChoicesIn(second.State.getState(), "RandomizeField"), expected);
});

await test("a wrong form of the changed members is reported and costs no other setting", async () => {
    await Promise.all(_wrong.map(async ([held, good, told]) => {
        const errors: string[] = [];
        const randomizer = await Start([TextWith({ GroupMax: 9 }, held)], SmallGame, errors);
        Assert.deepEqual(randomizer.State.getState(),
            { AutoRestore: true, Values: ValuesWith({ GroupMax: 9 }), ChangedMembers: good });
        Assert.deepEqual(errors, [`RandomizerSettings.json holds wrong values: ${told}.`]);
    }));
});

await test("a file without changed members or with those of an unknown group loads without a message", async () => {
    const errors: string[] = [];
    const texts = [JSON.stringify({ AutoRestore: true, Values: { SpawnPals: false } }),
        TextWith({ SpawnPals: false }, { Unknown: ["PalA"], RandomizeCages: [] })];
    const started = await Promise.all(texts.map(text => Start([text], SmallGame, errors)));
    const expected: IRandomizerState = {
        AutoRestore: true, Values: ValuesWith({ SpawnPals: false }), ChangedMembers: {},
    };
    Assert.deepEqual(started.map(randomizer => randomizer.State.getState()), [expected, expected]);
    Assert.deepEqual(errors, []);
});

await test("a member that its group lacks in the loaded game changes nothing", async () => {
    const texts: string[] = [];
    const randomizer = await Start(texts);
    Assert.throws(() => {
        Turn(randomizer, "SpawnPals", ["Cage:A"], false);
    }, /The group SpawnPals of the loaded game has no member with the name Cage:A\./);
    randomizer.UseGameLists(null);
    Assert.throws(() => {
        Turn(randomizer, "SpawnPals", ["PalA"], false);
    }, /has no member with the name PalA\./);
    await WaitForStorage();
    Assert.deepEqual(texts, []);
});

/** Makes the click, and returns the milliseconds until all that the page shows is known and the storage has it. */
async function TimeOf(randomizer: IRandomizerCommands, click: () => void): Promise<number> {
    const start = performance.now();
    click();
    const state = randomizer.State.getState();
    const members = randomizer.Members.getState();
    DisabledNow(RandomizerSettings, state, members);
    RandomizerSettings.filter(setting => setting.MemberKind !== null).forEach(({ Name: group }) => {
        GroupStateOf(RandomizerSettings, state, members, group);
    });
    await WaitForStorage();
    return performance.now() - start;
}

/** The milliseconds that the fastest of the clicks takes. */
async function FastestOf(randomizer: IRandomizerCommands, clicks: readonly (() => void)[]): Promise<number> {
    const times: number[] = [];

    for (const click of clicks) {
        times.push(await TimeOf(randomizer, click));
    }

    return Math.min(...times);
}

await test("a click takes less than 100 ms with 400 areas and 1,186 characters, half of them changed", async () => {
    const lists = LargeGame();
    const half = Array.from(MembersIn(lists), ([group, names]) =>
        [group, names.slice(0, names.length / 2)] as const);
    const randomizer = await Start([TextWith({}, Object.fromEntries(half))], lists);
    Assert.deepEqual([lists.Areas.length, lists.Characters.length], [400, 1186]);
    const clicked = half.slice(0, _clicks);
    const onMembers = await FastestOf(randomizer, clicked.map(([group, names]) => () => {
        Turn(randomizer, group, names.slice(0, 1), true);
    }));
    const onGroups = await FastestOf(randomizer, clicked.map(([group]) => () => {
        randomizer.SwitchGroup(group);
    }));
    Assert.ok(onMembers < _clickLimit, `The fastest click on a member took ${String(onMembers)} ms.`);
    Assert.ok(onGroups < _clickLimit, `The fastest click on a group took ${String(onGroups)} ms.`);
});