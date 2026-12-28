import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import type { SettingCondition } from "./SettingCondition.ts";
import { SettingNamed } from "./SettingNamed.ts";
import type { SettingType } from "./SettingType.ts";
import type { SettingValue } from "./SettingValue.ts";
import { LamballArea } from "./TestGameLists.ts";

/** The name under which a condition holds another one. */
const _not = "not";

/** The type of the values of each kind, as typeof gives it. */
const _valueTypes: ReadonlyMap<SettingType, string> = new Map<SettingType, string>([
    ["bool", "boolean"], ["int", "number"], ["decimal", "number"], ["choice", "string"], ["int list", "object"],
]);

/** The categories in the order of the first setting of each. */
const _categories: readonly RandomizerCategory[] = ["AreaSelections", "AreaGroupType", "SpawnGroupSettings",
    "Probability", "PossiblePalSpawns", "LevelAdjustment", "IndividualCountMultiplier", "AdditionalSettings"];

/**
 * The least and the greatest number of each setting with numbers in version 2.16.6, and the setting that held the
 * minimum of its range, or null for a setting that was no maximum of a range.
 */
const _numbers: readonly (readonly [string, number, number, string | null])[] = [
    ["SpawnListSize", 1, 999, null], ["VanillaPlusChance", 1, 99, null],
    ["GroupMin", 1, 99, null], ["GroupMax", 1, 99, "GroupMin"], ["GroupMinBoss", 1, 99, null],
    ["GroupMaxBoss", 1, 99, "GroupMinBoss"], ["Rarity67MinLevel", 1, 999, null], ["Rarity8UpMinLevel", 1, 999, null],
    ["BossesEverywhereChance", 1, 100, null], ["BossesEverywhereDungeonsChance", 1, 100, null],
    ["BossEggsChance", 1, 100, null], ["MaxCageRarity", 1, 20, null], ["WeightUniformMin", 1, 9999, null],
    ["WeightUniformMax", 1, 9999, "WeightUniformMin"], ["WeightCustom", 0, 9999, null], ["HumanRarity", 1, 20, null],
    ["HumanBossRarity", 1, 20, null], ["HumanWeight", 0, 99_999, null],
    ["HumanWeightAggro", 0, 99_999, null], ["WeightNightOnly", 0, 99_999, null], ["FieldLevel", 0, 9999, null],
    ["DungeonLevel", 0, 9999, null], ["FieldBossLevel", 0, 9999, null], ["DungeonBossLevel", 0, 9999, null],
    ["PredatorLevel", 0, 9999, null], ["CageLevel", 0, 9999, null], ["LevelCap", 1, 999, null],
    ["BossAddLevel", 0, 9999, null], ["RandomLevelMin", 1, 999, null], ["RandomLevelMax", 1, 999, "RandomLevelMin"],
    ["BaseCountMin", 0, 99, null], ["BaseCountMax", 1, 99, "BaseCountMin"], ["FieldCount", 0, 999, null],
    ["DungeonCount", 0, 999, null], ["FieldBossCount", 0, 999, null], ["DungeonBossCount", 0, 999, null],
    ["PredatorCount", 0, 999, null], ["CountClampMin", 0, 99, null], ["CountClampMax", 1, 99, "CountClampMin"],
    ["CountClampFirstMin", 0, 99, null], ["CountClampFirstMax", 1, 99, "CountClampFirstMin"],
    ["CountClampBossMin", 0, 99, null], ["CountClampBossMax", 1, 99, "CountClampBossMin"],
    ["CountClampFirstBossMin", 0, 99, null], ["CountClampFirstBossMax", 1, 99, "CountClampFirstBossMin"],
    ["RandomSeed", 0, 999_999_999, null], ["EggRespawnHours", 0, 99, null], ["EggRespawnMinutes", 0, 99, null],
    ["EggRespawnSeconds", 0, 99, null],
];

/** The internal names of the settings. */
const _names: readonly string[] = RandomizerSettings.map(setting => setting.Name);

/** The pairs of a name and a value in the condition and in those that it holds. */
function PairsIn(condition: SettingCondition): readonly (readonly [string, SettingValue])[] {
    return Object.entries(condition).flatMap(([name, wanted]) =>
        typeof wanted === "object" ? PairsIn(wanted) : [[name, wanted] as const]);
}

/** The names under which the condition and those that it holds have a condition, without the places in lists. */
function ConditionNames(condition: SettingCondition): readonly string[] {
    const inside = Object.entries(condition).flatMap(([name, wanted]) =>
        typeof wanted === "object" ? [name, ...ConditionNames(wanted)] : []);
    return inside.filter(name => !/^\d+$/.test(name));
}

/** The place of the setting with the name in the list. Throws when the list has none. */
function PlaceOf(name: string): number {
    Assert.ok(_names.includes(name), name);
    return _names.indexOf(name);
}

/** The numbers in the default value of the setting. */
function DefaultNumbers({ Default: start }: IRandomizerSetting): readonly number[] {
    return typeof start === "object" ? start : [start].filter(value => typeof value === "number");
}

/** Fails when the conditions of the setting name one that is missing, its own one or a value that no choice gives. */
function CheckConditions(setting: IRandomizerSetting): void {
    PairsIn(setting.NoEffect).forEach(([name, value]) => {
        const named = SettingNamed(RandomizerSettings, name);
        Assert.notEqual(name, setting.Name);
        Assert.equal(typeof value, typeof named.Default, name);
        Assert.ok(named.Choices?.some(choice => choice === value) ?? typeof value === "boolean", name);
    });
    Assert.ok(ConditionNames(setting.NoEffect).every(name => name === _not), setting.Name);
}

await test("the page has 117 settings, each with a name of its own, in eight categories", () => {
    Assert.equal(new Set(_names).size, _names.length);
    Assert.equal(_names.length, 117);
    Assert.deepEqual([...new Set(RandomizerSettings.map(setting => setting.Category))], _categories);
    Assert.equal(RandomizerSettings.filter(setting => setting.Category === "AdditionalSettings").length, 9);
});

await test("each default value has the type of its setting and lies within its limits or among its choices", () => {
    RandomizerSettings.forEach(setting => {
        const { Name: name, Type: type, Default: start, Choices: choices, Least: least, Greatest: greatest } = setting;
        const hasNumbers = ["int", "decimal", "int list"].includes(type);
        Assert.equal(typeof start, _valueTypes.get(type), name);
        Assert.deepEqual([least !== null, greatest !== null, choices !== null],
            [hasNumbers, hasNumbers, type === "choice"], name);
        Assert.ok(choices?.some(choice => choice === start) ?? true, name);
        Assert.ok(DefaultNumbers(setting).every(value => value >= (least ?? 0) && value <= (greatest ?? 0)), name);
    });
});

await test("each number has the limits and the minimum of its range that version 2.16.6 gave it", () => {
    const numbers = RandomizerSettings.filter(setting => setting.Least !== null || setting.Greatest !== null);
    Assert.deepEqual(numbers.map(setting => [setting.Name, setting.Least, setting.Greatest, setting.RangeStart]),
        _numbers);
});

await test("exactly one option of each group is on at first", () => {
    const options = RandomizerSettings.filter(setting => setting.Group !== null);
    const chosen = options.filter(option => option.Default === true).map(option => option.Name);
    Assert.deepEqual(chosen, ["MethodFull", "GroupRandom", "WeightTypeCustom"]);
    Assert.equal(new Set(options.map(option => option.Group)).size, chosen.length);
});

await test("the minimum of a range stands before its maximum, and a cap is a level without limits of others", () => {
    RandomizerSettings.forEach(setting => {
        const { Name: name, RangeStart: rangeStart, Cap: cap } = setting;
        Assert.ok(rangeStart === null || PlaceOf(rangeStart) < PlaceOf(name), name);
        const holder = cap === null ? null : SettingNamed(RandomizerSettings, cap);
        Assert.deepEqual([holder?.Type ?? "int", holder?.RangeStart ?? null, holder?.Cap ?? null], ["int", null, null]);
    });
    Assert.deepEqual(RandomizerSettings.filter(setting => setting.Cap !== null).map(setting => setting.Name),
        ["Rarity67MinLevel", "Rarity8UpMinLevel", "RandomLevelMin", "RandomLevelMax"]);
});

await test("each area and each character belongs to a switch of its category, and one setting keeps an area", () => {
    const switches = RandomizerSettings.filter(setting => setting.MemberKind !== null);
    const kinds = Array.from(Map.groupBy(switches, setting => setting.MemberKind), ([kind, settings]) =>
        [kind, settings.length, ...new Set(settings.map(setting => setting.Category))]);
    Assert.deepEqual(kinds, [["areas", 8, "AreaSelections"], ["characters", 19, "PossiblePalSpawns"]]);
    Assert.ok(switches.every(setting => setting.Type === "bool" && setting.Group === null));
    const keepers = RandomizerSettings.filter(setting => setting.KeptArea !== null);
    Assert.deepEqual(keepers.map(setting => [setting.Name, setting.KeptArea, setting.NoEffect]),
        [["StartSheepBall", LamballArea, []]]);
});

await test("each condition names settings that exist, with a value that they can have, and no setting itself", () => {
    RandomizerSettings.forEach(CheckConditions);
});