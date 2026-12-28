import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import type { SettingCondition } from "./SettingCondition.ts";
import type { SettingType } from "./SettingType.ts";
import type { SettingValue } from "./SettingValue.ts";

/** The name under which a condition holds another one. */
const _not = "not";

/** The type of the values of each kind, as typeof gives it. */
const _valueTypes: ReadonlyMap<SettingType, string> = new Map<SettingType, string>([
    ["bool", "boolean"], ["int", "number"], ["decimal", "number"], ["choice", "string"], ["int list", "object"],
]);

/** The categories in the order of the first setting of each. The last one has no name in the file. */
const _categories: readonly (string | null)[] = ["Randomize", "Probability", "Area Group Type", "Spawn Group Settings",
    "Possible Pal Spawns", "Level Adjustment", "Individual Count Multiplier", null];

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
    const conditions = [setting.NoEffect, setting.Substitute?.when ?? []];
    conditions.flatMap(condition => PairsIn(condition)).forEach(([name, value]) => {
        const named = RandomizerSettings[PlaceOf(name)];
        Assert.notEqual(name, setting.Name);
        Assert.equal(typeof value, typeof named?.Default, name);
        Assert.ok(named?.Choices?.some(choice => choice === value) ?? typeof value === "boolean", name);
    });
    Assert.ok(conditions.flatMap(condition => ConditionNames(condition)).every(name => name === _not), setting.Name);
}

await test("the page has 116 settings, each with a name of its own, in eight categories", () => {
    Assert.equal(new Set(_names).size, 116);
    Assert.equal(_names.length, 116);
    Assert.deepEqual([...new Set(RandomizerSettings.map(setting => setting.Category))], _categories);
    Assert.equal(RandomizerSettings.filter(setting => setting.Category === null).length, 7);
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
        const holder = cap === null ? undefined : RandomizerSettings[PlaceOf(cap)];
        Assert.deepEqual([holder?.Type ?? "int", holder?.RangeStart ?? null, holder?.Cap ?? null], ["int", null, null]);
    });
    Assert.deepEqual(RandomizerSettings.filter(setting => setting.Cap !== null).map(setting => setting.Name),
        ["Rarity67MinLevel", "Rarity8UpMinLevel", "RandomLevelMin", "RandomLevelMax"]);
});

await test("each condition names settings that exist, with a value that they can have, and no setting itself", () => {
    RandomizerSettings.forEach(CheckConditions);
});