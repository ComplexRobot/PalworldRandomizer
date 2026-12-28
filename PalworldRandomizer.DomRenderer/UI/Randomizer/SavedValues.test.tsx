import Assert from "node:assert/strict";
import { test } from "node:test";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import { ReleasedValues, SavedValues } from "./SavedValues.ts";
import type { SettingValues } from "./SettingValues.ts";
import { ValuesWith } from "./TestRandomizerValues.ts";
import { DefaultWeights } from "./TestWeights.ts";

/** What a file holds, and the values for it that are no defaults. */
type Case = readonly [object, SettingValues];

/** Files that leave out settings. */
const _missing: readonly Case[] = [
    [{}, {}],
    [{ GroupMin: 5 }, { GroupMin: 5, GroupMax: 5 }],
    [{ MethodNone: true }, { MethodFull: false, MethodNone: true }],
    // The default option comes after this one, so it stays on.
    [{ GroupVanilla: true }, {}],
    [{ PredatorChance: 40, Other: null }, {}],
    // Neither a file of version 2.x nor one from before the setting holds SpawnAdditionalSymbols.
    [{ SpawnPals: false, SpawnVillagers: false },
        { SpawnPals: false, SpawnVillagers: false, SpawnAdditionalSymbols: false }],
];

/** Files with values that .NET reads from a text or not at all. */
const _unreadable: readonly Case[] = [
    [{ GroupMin: 2, GroupMax: null }, { GroupMin: 2, GroupMax: 2 }],
    [{ GroupMinBoss: "x", GroupMaxBoss: "" }, { GroupMinBoss: 1, GroupMaxBoss: 1 }],
    [{ CountClampFirstMin: 5.5, CountClampMax: {} }, { CountClampFirstMin: 0, CountClampMax: 1 }],
    [{ LevelCap: 70, RandomLevelMax: null }, { LevelCap: 70, RandomLevelMax: 70 }],
    [{ LevelCap: 10, RandomLevelMax: 5, Rarity67MinLevel: null, Rarity8UpMinLevel: null },
        { LevelCap: 10, RandomLevelMax: 5, Rarity67MinLevel: 10, Rarity8UpMinLevel: 10 }],
    [{ LevelCap: null, HumanWeight: 3_000_000_000, SpawnPals: null }, {}],
    [{ WeightCustomMode: "Other", LevelScaleMode: 1 }, {}],
    [{ GroupMax: " 7 ", WeightNightOnly: "1.5", NightOnly: "False", SpawnPals: 0 },
        { GroupMax: 7, WeightNightOnly: 1.5, NightOnly: false, SpawnPals: false }],
];

/** Files with numbers outside the limits, of which 2.16.6 kept those that only its form did not let the user type. */
const _outside: readonly Case[] = [
    [{ VanillaPlusChance: 100, BossEggsChance: 101, HumanRarity: 25 },
        { VanillaPlusChance: 99, BossEggsChance: 100, HumanRarity: 20 }],
    [{ SpawnListSize: 0, RandomLevelMin: -1, WeightNightOnly: -0.5 },
        { SpawnListSize: 1, RandomLevelMin: 1, WeightNightOnly: 0 }],
    [{ GroupMin: 4, GroupMax: 2 }, { GroupMin: 4, GroupMax: 4 }],
    [{ GroupMax: 500 }, { GroupMax: 500 }],
];

/** Files with two options of a group, or with none. */
const _options: readonly Case[] = [
    [{ MethodCustomSize: true, MethodGlobalSwap: true }, { MethodFull: false, MethodGlobalSwap: true }],
    [{ MethodFull: false, WeightTypeCustom: false }, {}],
];

/** Files with levels above the cap, which 2.16.6 lowered also while the cap was off. */
const _caps: readonly Case[] = [
    [{ LevelCap: 50, RandomLevelMax: 65 }, { LevelCap: 50, RandomLevelMax: 50 }],
    [{ LevelCap: 200, RandomLevelMin: 90, RandomLevelMax: 150 },
        { LevelCap: 200, RandomLevelMin: 80, RandomLevelMax: 80 }],
    [{ EnableLevelCap: true, LevelCap: 200, RandomLevelMax: 150 },
        { EnableLevelCap: true, LevelCap: 200, RandomLevelMax: 150 }],
];

/** Fails when 2.16.6 made other values of the files of the cases. */
function CheckCases(cases: readonly Case[]): void {
    cases.forEach(([saved, changes]) => {
        Assert.deepEqual(ReleasedValues(RandomizerSettings, saved), ValuesWith(changes), JSON.stringify(saved));
    });
}

/** The weights of the rarities that a file with the weights gives. */
function WeightsFor(saved: unknown): unknown {
    return ReleasedValues(RandomizerSettings, { WeightCustom: saved }).WeightCustom;
}

await test("a missing setting has its default value, and an unknown one counts for nothing", () => {
    CheckCases(_missing);
});

await test("a value that cannot be read becomes the one that 2.16.6 took for it", () => {
    CheckCases(_unreadable);
});

await test("a number outside the limits that 2.16.6 checked moves to the nearest one", () => {
    CheckCases(_outside);
});

await test("the last chosen option of a group counts, and the default one when none is chosen", () => {
    CheckCases(_options);
});

await test("a file of 2.x has no level above its cap or above the limit of the randomizer", () => {
    CheckCases(_caps);
});

await test("a list keeps the weights that the page offers, and lacking or unreadable ones have their defaults", () => {
    Assert.deepEqual(WeightsFor(undefined), DefaultWeights);
    Assert.deepEqual(WeightsFor("60"), DefaultWeights);
    Assert.deepEqual(WeightsFor([9, -1, null, 3]), DefaultWeights.with(1, 0).with(3, 3));
    Assert.deepEqual(WeightsFor(Array.from({ length: 30 }, () => 7)),
        DefaultWeights.map(weight => weight === 0 ? 0 : 7));
});

await test("values that the app saved come back as they were, also below a level cap that is off", () => {
    const values = ValuesWith({
        MethodFull: false, MethodNone: true, LevelCap: 50, RandomLevelMax: 70, WeightNightOnly: 0.25, GroupMin: 2,
        LevelScaleMode: "Random", WeightCustom: DefaultWeights.with(20, 9), SpawnPals: false,
    });
    Assert.deepEqual(SavedValues(RandomizerSettings, values), values);
});