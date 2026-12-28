import Assert from "node:assert/strict";
import { test } from "node:test";
import { DisabledSettings } from "./DisabledSettings.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import type { SettingValues } from "./SettingValues.ts";
import { ValuesWith } from "./TestRandomizerValues.ts";

/** The settings that have no effect with the default values, in the order of the page. */
const _disabledAtFirst: readonly string[] = ["SpawnListSize", "VanillaPlusChance", "VanillaPlusFilter",
    "VanillaMergeFilter", "Rarity8UpSanity", "EqualizeAreaRarity", "WeightUniformMin", "WeightUniformMax",
    "LevelCap", "ForceAddLevel", "RandomLevelMin", "RandomLevelMax", "RandomSeed"];

/** The changes that turn off all eight switches of the areas. */
const _noAreas: SettingValues = {
    RandomizeField: false, RandomizeDungeons: false, RandomizeDungeonBosses: false, RandomizeFieldBosses: false,
    RandomizeCages: false, RandomizeEggs: false, RandomizeAllArea: false, RandomizeSingleSpawns: false,
};

/** The changes that turn off the ten switches of the humans that are on at first. */
const _noHumans: SettingValues = {
    SpawnHumans: false, SpawnPolice: false, SpawnGuards: false, SpawnTraders: false, SpawnPalTraders: false,
    SpawnHumanBosses: false, SpawnSpecial: false, SpawnTowerHumans: false, SpawnUselessHumans: false,
    SpawnVillagers: false,
};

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
    [
        { RandomSeedLocked: true, MethodFull: false, MethodNone: true, VanillaPlus: true, VanillaMerge: true,
            WeightTypeUniform: true, WeightTypeCustom: false, LevelScaleMode: "Random" },
        ["RandomSeedLocked", "VanillaPlus", "VanillaMerge", "GroupVanilla", "GroupRandom", "FieldBossExtended",
            "GroupMin", "GroupMax", "GroupMinBoss", "GroupMaxBoss", "MultiBoss", "VanillaRestrict", "RarityLevelBoost",
            "Rarity67MinLevel", "Rarity8UpMinLevel", "Rarity9UpBossOnly", "Rarity8UpSolo", "MixHumanAndPal",
            "SeparateAggroHumans", "BossesEverywhere", "BossesEverywhereChance", "BossesEverywhereDungeons",
            "BossesEverywhereDungeonsChance", "BossEggs", "BossEggsChance", "SeparateFlying", "AllowCagedHumans",
            "WeightTypeUniform", "WeightTypeCustom", "WeightCustom", "WeightCustomMode", "HumanRarity",
            "HumanBossRarity", "MaxCageRarity", "WeightAdjustProbability", "WeightPrioritizeBoss", "HumanWeight",
            "HumanWeightAggro", "WeightNightOnly", "OverflowFixMode", "FieldLevel", "DungeonLevel", "FieldBossLevel",
            "DungeonBossLevel", "PredatorLevel", "CageLevel", "BossAddLevel", "BaseCountMin", "BaseCountMax"],
        ["RandomLevelMin", "RandomLevelMax"],
    ],
    [_noAreas,
        ["GroupMin", "GroupMax", "GroupMinBoss", "GroupMaxBoss", "Rarity8UpSolo", "MixHumanAndPal",
            "SeparateAggroHumans", "BossesEverywhere", "BossesEverywhereChance", "BossesEverywhereDungeons",
            "BossesEverywhereDungeonsChance", "BossEggs", "BossEggsChance", "SeparateFlying", "AllowCagedHumans",
            "MaxCageRarity", "SpawnAlphas", "SpawnRaidBosses", "SpawnPredators", "SpawnHumanBosses",
            "SpawnTerrariaBosses", "FieldLevel", "DungeonLevel", "FieldBossLevel", "DungeonBossLevel", "CageLevel",
            "BossAddLevel", "FieldCount", "DungeonCount", "FieldBossCount", "DungeonBossCount", "NightOnly",
            "NightOnlyDungeons", "NightOnlyDungeonBosses", "NightOnlyBosses"],
        []],
    [{ ..._noAreas, MethodFull: false, MethodCustomSize: true, FieldBossExtended: false },
        ["GroupMin", "GroupMax", "GroupMinBoss", "GroupMaxBoss", "Rarity8UpSolo", "MixHumanAndPal",
            "SeparateAggroHumans", "BossesEverywhere", "BossesEverywhereChance", "BossesEverywhereDungeons",
            "BossesEverywhereDungeonsChance", "BossEggs", "BossEggsChance", "SeparateFlying", "AllowCagedHumans",
            "MaxCageRarity", "FieldLevel", "DungeonLevel", "FieldBossLevel", "DungeonBossLevel",
            "CageLevel", "BossAddLevel", "FieldCount", "DungeonCount", "FieldBossCount", "DungeonBossCount",
            "NightOnly", "NightOnlyDungeons", "NightOnlyDungeonBosses", "NightOnlyBosses"],
        ["EqualizeAreaRarity"]],
    [_noHumans, ["AllowCagedHumans", "HumanRarity", "HumanBossRarity", "HumanWeight", "HumanWeightAggro"], []],
    [{ ..._noHumans, SpawnAdditionalSymbols: true }, [], []],
    [{ VanillaPlus: true, RarityLevelBoost: false, BossEggs: false, NightOnly: false },
        ["Rarity67MinLevel", "Rarity8UpMinLevel", "BossEggsChance", "WeightNightOnly", "OverflowFixMode"],
        ["VanillaPlusChance", "VanillaPlusFilter", "ForceAddLevel"]],
    [{ GroupVanilla: true, GroupRandom: false, Rarity8UpSolo: false, WeightTypeUniform: true, WeightTypeCustom: false },
        ["GroupMin", "GroupMax", "GroupMinBoss", "GroupMaxBoss", "MultiBoss", "Rarity8UpSolo", "MixHumanAndPal",
            "SeparateAggroHumans", "SeparateFlying", "WeightCustom", "WeightCustomMode", "HumanRarity",
            "HumanBossRarity", "WeightAdjustProbability", "WeightPrioritizeBoss", "BaseCountMin", "BaseCountMax"],
        ["WeightUniformMin", "WeightUniformMax", "ForceAddLevel"]],
    [{ MultiBoss: true, ForceAddLevel: true },
        ["BossAddLevel"],
        []],
    [{ MethodFull: false, MethodLocalSwap: true, VanillaMerge: true, MultiBoss: true, VanillaRestrict: true },
        ["BossAddLevel"],
        ["VanillaMergeFilter", "ForceAddLevel"]],
    [
        { RandomizeDungeonBosses: false, RandomizeFieldBosses: false, RandomizeAllArea: false, GroupVanilla: true,
            GroupRandom: false, BossesEverywhere: false, BossesEverywhereDungeons: false },
        ["GroupMin", "GroupMax", "GroupMinBoss", "GroupMaxBoss", "MultiBoss", "Rarity8UpSolo", "MixHumanAndPal",
            "SeparateAggroHumans", "BossesEverywhereChance", "BossesEverywhereDungeonsChance", "SeparateFlying",
            "BossAddLevel", "BaseCountMin", "BaseCountMax", "NightOnlyDungeonBosses", "NightOnlyBosses"],
        [],
    ],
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