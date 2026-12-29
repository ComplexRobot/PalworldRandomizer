import Assert from "node:assert/strict";
import { test } from "node:test";
import type { SwitchState } from "../Shared/SwitchState.ts";
import type { ChangedMembers } from "./ChangedMembers.ts";
import { type GroupMembers, MembersIn } from "./GroupMembers.ts";
import { DisabledNow, GroupStateOf } from "./GroupState.ts";
import { KeptAreas } from "./MemberRules.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import type { SettingValues } from "./SettingValues.ts";
import { LamballArea, SmallGame } from "./TestGameLists.ts";
import { AllOff, StateWith, ValuesWith } from "./TestRandomizerValues.ts";

/**
 * The values that are no defaults and the changed members, then a group, and what its switch shows with the lists of
 * the game and without them.
 */
type Case = readonly [SettingValues, ChangedMembers, string, SwitchState, SwitchState];

/** The members of each group in the made-up game. */
const _members: GroupMembers = MembersIn(SmallGame);

/** Groups with all, some and none of their members on. */
const _groups: readonly Case[] = [
    [{}, {}, "RandomizeCages", "On", "On"],
    [{ RandomizeCages: false }, {}, "RandomizeCages", "Off", "Off"],
    [{}, { RandomizeCages: ["Cage:A"] }, "RandomizeCages", "Mixed", "Mixed"],
    [{ RandomizeCages: false }, { RandomizeCages: ["Cage:A"] }, "RandomizeCages", "Mixed", "Mixed"],
    [{}, { RandomizeCages: ["Cage:A", "Cage:B"] }, "RandomizeCages", "Off", "Mixed"],
    [{}, { RandomizeCages: ["Cage:A"] }, "SpawnPals", "On", "On"],
    [{}, { SpawnAdditionalSymbols: ["OtherA"] }, "SpawnAdditionalSymbols", "Mixed", "Mixed"],
];

/** Groups with a changed member that the game does not have or has in another group, and groups without any member. */
const _others: readonly Case[] = [
    [{}, { RandomizeCages: ["Cage:Gone"] }, "RandomizeCages", "On", "Mixed"],
    [{}, { RandomizeCages: ["PalA"] }, "RandomizeCages", "On", "Mixed"],
    [{}, {}, "RandomizeEggs", "On", "On"],
    [{ RandomizeEggs: false }, {}, "RandomizeEggs", "Off", "Off"],
];

/** The group with the area that Lamball At Start leaves as it is, with this setting on and off. */
const _lamball: readonly Case[] = [
    [{}, { RandomizeField: [LamballArea] }, "RandomizeField", "On", "On"],
    [{ RandomizeField: false }, { RandomizeField: [LamballArea] }, "RandomizeField", "Off", "Off"],
    [{}, { RandomizeField: ["FieldA", "FieldB"] }, "RandomizeField", "Off", "Mixed"],
    [{ StartSheepBall: false }, { RandomizeField: [LamballArea] }, "RandomizeField", "Mixed", "Mixed"],
    [{ StartSheepBall: false }, { RandomizeField: ["FieldA", "FieldB"] }, "RandomizeField", "Mixed", "Mixed"],
];

/** The changes that turn off every group of areas. */
const _noAreas: SettingValues = AllOff("areas");

/** The changes that turn off every group of characters. */
const _noCharacters: SettingValues = AllOff("characters");

/** Fails when the switch of a group shows another state than its case tells. */
function RequireCases(cases: readonly Case[]): void {
    cases.forEach(([changes, changed, group, loaded, unloaded]) => {
        const state = StateWith(changes, changed);
        const shown = [_members, null].map(members => GroupStateOf(RandomizerSettings, state, members, group));
        Assert.deepEqual(shown, [loaded, unloaded], JSON.stringify([changes, changed]));
    });
}

/** Whether the setting of the name is disabled with these changes, with the lists of the game and without them. */
function DisabledWith(name: string, changes: SettingValues, changed: ChangedMembers): readonly boolean[] {
    const state = StateWith(changes, changed);
    return [_members, null].map(members => DisabledNow(RandomizerSettings, state, members).has(name));
}

await test("a group shows on, off or mixed by all of its members, and without the game by what is saved", () => {
    RequireCases(_groups);
});

await test("a name counts only in the group that has it in the game, and an empty group shows its switch", () => {
    RequireCases(_others);
});

await test("the area of Lamball At Start does not count for its group while that setting is on", () => {
    RequireCases(_lamball);
});

await test("a condition takes a group for on while one of its members is on", () => {
    Assert.deepEqual(DisabledWith("MaxCageRarity", { RandomizeCages: false }, {}), [true, true]);
    Assert.deepEqual(DisabledWith("MaxCageRarity", { RandomizeCages: false }, { RandomizeCages: ["Cage:A"] }),
        [false, false]);
    Assert.deepEqual(DisabledWith("MaxCageRarity", {}, { RandomizeCages: ["Cage:A"] }), [false, false]);
    Assert.deepEqual(DisabledWith("MaxCageRarity", {}, { RandomizeCages: ["Cage:A", "Cage:B"] }), [true, false]);
});

await test("one of the additional symbols is enough for the settings about humans", () => {
    ["AllowCagedHumans", "HumanRarity", "HumanBossRarity", "HumanWeight", "HumanWeightAggro"].forEach(name => {
        Assert.deepEqual(DisabledWith(name, _noCharacters, {}), [true, true], name);
        Assert.deepEqual(DisabledWith(name, _noCharacters, { SpawnAdditionalSymbols: ["OtherA"] }), [false, false],
            name);
    });
});

await test("the area of Lamball At Start counts for no condition while that setting is on, which stays usable", () => {
    const changed: ChangedMembers = { RandomizeField: [LamballArea] };
    Assert.deepEqual(DisabledWith("NightOnly", _noAreas, changed), [true, true]);
    Assert.deepEqual(DisabledWith("NightOnly", { ..._noAreas, StartSheepBall: false }, changed), [false, false]);
    Assert.deepEqual(DisabledWith("StartSheepBall", _noAreas, {}), [false, false]);
});

await test("Lamball At Start keeps its area while it is on", () => {
    const kept = [true, false].map(isOn =>
        Array.from(KeptAreas(RandomizerSettings, ValuesWith({ StartSheepBall: isOn }))));
    Assert.deepEqual(kept, [[[LamballArea, "StartSheepBall"]], []]);
});