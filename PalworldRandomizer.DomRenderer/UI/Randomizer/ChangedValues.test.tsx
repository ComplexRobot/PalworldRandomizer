import Assert from "node:assert/strict";
import { test } from "node:test";
import { ChangedValues } from "./ChangedValues.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import { LimitsOf } from "./SettingLimits.ts";
import { SettingNamed } from "./SettingNamed.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";
import { ValuesWith } from "./TestRandomizerValues.ts";

/** A change of a setting. */
type Change = readonly [string, SettingValue];

/** What a change does: the values before it that are no defaults, the change, and the values after it that are none. */
type Case = readonly [SettingValues, Change, SettingValues];

/** Changes of one end of a range. */
const _ranges: readonly Case[] = [
    [{}, ["GroupMin", 7], { GroupMin: 7, GroupMax: 7 }],
    [{ GroupMin: 2 }, ["GroupMax", 1], { GroupMin: 2, GroupMax: 2 }],
    [{ GroupMin: 3 }, ["GroupMin", 1], { GroupMin: 1, GroupMax: 3 }],
    [{}, ["CountClampMin", 9], { CountClampMin: 9, CountClampMax: 9 }],
    [{}, ["CountClampMax", 0], { CountClampMax: 1 }],
    [{}, ["WeightUniformMin", 20], { WeightUniformMin: 20, WeightUniformMax: 20 }],
];

/** Changes of the level cap and of the levels below it. */
const _caps: readonly Case[] = [
    [{ LevelCap: 20 }, ["EnableLevelCap", true],
        { LevelCap: 20, EnableLevelCap: true, RandomLevelMax: 20, Rarity8UpMinLevel: 20 }],
    [{ EnableLevelCap: true }, ["LevelCap", 10], {
        EnableLevelCap: true, LevelCap: 10, RandomLevelMax: 10, Rarity67MinLevel: 10, Rarity8UpMinLevel: 10,
    }],
    [{}, ["LevelCap", 10], { LevelCap: 10 }],
    [{ LevelCap: 10 }, ["RandomLevelMin", 999], { LevelCap: 10, RandomLevelMin: 80, RandomLevelMax: 80 }],
    [{ LevelCap: 200, EnableLevelCap: true, RandomLevelMin: 100, RandomLevelMax: 150 }, ["EnableLevelCap", false],
        { LevelCap: 200, RandomLevelMin: 80, RandomLevelMax: 80 }],
];

/** Changes of single settings, and one beside a number of a file that is above the greatest one of the page. */
const _others: readonly Case[] = [
    [{}, ["VanillaPlusChance", 100], { VanillaPlusChance: 99 }],
    [{}, ["OverflowFixMode", "Scale All"], { OverflowFixMode: "Scale All" }],
    [{}, ["WeightCustom", [-1, 10_000, 5]], { WeightCustom: [0, 9999, 5] }],
    [{ GroupMax: 500 }, ["SpawnPals", false], { GroupMax: 500, SpawnPals: false }],
];

/** Fails when a change of the cases leads to other values. */
function CheckCases(cases: readonly Case[]): void {
    cases.forEach(([before, [name, value], after]) => {
        Assert.deepEqual(ChangedValues(RandomizerSettings, ValuesWith(before), name, value), ValuesWith(after), name);
    });
}

/** The least and the greatest value of the setting after the changes. */
function LimitsWith(name: string, changes: SettingValues): readonly number[] {
    const limits = LimitsOf(RandomizerSettings, SettingNamed(RandomizerSettings, name), ValuesWith(changes));
    return [limits.Least, limits.Greatest];
}

await test("the maximum of a range stops at its minimum, and a higher minimum takes the maximum along", () => {
    CheckCases(_ranges);
});

await test("the level cap lowers four levels while it is on, and 80 does while it is off", () => {
    CheckCases(_caps);
});

await test("a value stops at the limits of its setting, and the other values stay", () => {
    CheckCases(_others);
});

await test("each number stops at both limits", () => {
    const values = ValuesWith({ EnableLevelCap: true, LevelCap: 999 });
    RandomizerSettings.filter(({ Type: type }) => type === "int" || type === "decimal").forEach(setting => {
        const limits = LimitsOf(RandomizerSettings, setting, values);
        const least = ChangedValues(RandomizerSettings, values, setting.Name, -Infinity)[setting.Name];
        const greatest = ChangedValues(RandomizerSettings, values, setting.Name, Infinity)[setting.Name];
        Assert.deepEqual([least, greatest], [limits.Least, limits.Greatest], setting.Name);
        Assert.equal(greatest, setting.Greatest, setting.Name);
    });
});

await test("a chosen option turns off the others of its group, and none goes off by itself", () => {
    RandomizerSettings.filter(setting => setting.Group !== null).forEach(option => {
        const values = ChangedValues(RandomizerSettings, ValuesWith({}), option.Name, true);
        const chosen = RandomizerSettings.filter(({ Group: group, Name: name }) =>
            group === option.Group && values[name] === true);
        Assert.deepEqual(chosen, [option]);
        Assert.equal(ChangedValues(RandomizerSettings, values, option.Name, false), values);
    });
});

await test("the limits of a number follow the other settings", () => {
    Assert.deepEqual(LimitsWith("GroupMin", {}), [1, 99]);
    Assert.deepEqual(LimitsWith("GroupMax", { GroupMin: 4 }), [4, 99]);
    Assert.deepEqual(LimitsWith("GroupMax", { GroupMin: 500 }), [500, 500]);
    Assert.deepEqual(LimitsWith("CountClampMax", {}), [1, 99]);
    Assert.deepEqual(LimitsWith("RandomLevelMax", { LevelCap: 50, RandomLevelMin: 3 }), [3, 80]);
    Assert.deepEqual(LimitsWith("Rarity67MinLevel", { LevelCap: 50, EnableLevelCap: true }), [1, 50]);
});