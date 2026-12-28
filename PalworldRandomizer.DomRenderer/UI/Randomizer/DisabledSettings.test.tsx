import Assert from "node:assert/strict";
import { test } from "node:test";
import { DisabledSettings } from "./DisabledSettings.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import type { SettingValues } from "./SettingValues.ts";
import { ValuesWith } from "./TestRandomizerValues.ts";

/** The settings that have no effect with the default values, in the order of the page. */
const _disabledAtFirst: readonly string[] = ["RandomSeed", "EqualizeAreaRarity", "SpawnListSize", "VanillaPlusChance",
    "VanillaPlusFilter", "VanillaMergeFilter", "Rarity8UpSanity", "WeightUniformMin", "WeightUniformMax", "LevelCap",
    "ForceAddLevel", "RandomLevelMin", "RandomLevelMax"];

/** Changes of the default values, each with the settings that they disable and those that they enable. */
const _changes: readonly (readonly [SettingValues, readonly string[], readonly string[]])[] = [
    [{ RandomSeedLocked: true }, [], ["RandomSeed"]],
    [{ EnableLevelCap: true }, [], ["LevelCap"]],
    [{ LevelScaleMode: "Random" },
        ["FieldLevel", "DungeonLevel", "FieldBossLevel", "DungeonBossLevel", "PredatorLevel", "CageLevel",
            "BossAddLevel"],
        ["RandomLevelMin", "RandomLevelMax"]],
    [{ VanillaPlus: true }, ["WeightNightOnly"], ["VanillaPlusChance", "VanillaPlusFilter", "ForceAddLevel"]],
    [{ MethodFull: false, MethodGlobalSwap: true, BossesEverywhere: false, BossesEverywhereDungeons: false },
        ["VanillaRestrict", "BossesEverywhereChance", "BossesEverywhereDungeonsChance"], []],
    [{ MethodFull: false, MethodGlobalSwap: true }, [], []],
];

/** The names of the disabled settings with the changed values, in the order of the page. */
function DisabledWith(changes: SettingValues): readonly string[] {
    return [...DisabledSettings(RandomizerSettings, ValuesWith(changes))];
}

await test("the settings without an effect at first are disabled", () => {
    Assert.deepEqual(DisabledWith({}), _disabledAtFirst);
});

await test("a change disables the settings that it leaves without an effect and enables the others", () => {
    _changes.forEach(([changes, added, removed]) => {
        const disabled = DisabledWith(changes);
        Assert.deepEqual(disabled.filter(name => !_disabledAtFirst.includes(name)).sort(), [...added].sort());
        Assert.deepEqual(_disabledAtFirst.filter(name => !disabled.includes(name)).sort(), [...removed].sort());
    });
});