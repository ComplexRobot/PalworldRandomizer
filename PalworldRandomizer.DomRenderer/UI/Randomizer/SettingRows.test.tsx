import Assert from "node:assert/strict";
import { test } from "node:test";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import { SettingNamed } from "./SettingNamed.ts";
import { RowsOf } from "./SettingRows.ts";
import { AccessibleName, ChoiceName, ControlName, RowDescription, RowName } from "./SettingTexts.ts";

/** The settings of each row that has several. */
const _sharedRows: readonly (readonly string[])[] = [
    ["RandomSeed", "RandomSeedLocked"],
    ["MethodCustomSize", "SpawnListSize"],
    ["VanillaPlus", "VanillaPlusChance"],
    ["GroupMin", "GroupMax"],
    ["GroupMinBoss", "GroupMaxBoss"],
    ["RarityLevelBoost", "Rarity67MinLevel", "Rarity8UpMinLevel"],
    ["BossesEverywhere", "BossesEverywhereChance"],
    ["BossesEverywhereDungeons", "BossesEverywhereDungeonsChance"],
    ["BossEggs", "BossEggsChance"],
    ["WeightTypeUniform", "WeightUniformMin", "WeightUniformMax"],
    ["EnableLevelCap", "LevelCap"],
    ["RandomLevelMin", "RandomLevelMax"],
    ["BaseCountMin", "BaseCountMax"],
    ["CountClampMin", "CountClampMax"],
    ["CountClampFirstMin", "CountClampFirstMax"],
    ["CountClampBossMin", "CountClampBossMax"],
    ["CountClampFirstBossMin", "CountClampFirstBossMax"],
    ["EggRespawnHours", "EggRespawnMinutes", "EggRespawnSeconds"],
];

/** The names of the rows whose names the old form did not hold. */
const _newNames: readonly (readonly [string, string])[] = [
    ["GroupMinBoss", "Randomized Group Size (Bosses)"],
    ["HumanBossRarity", "Human Boss Rarity"],
    ["WeightCustom", "Weight Of Each Rarity"],
];

/** The names of the texts of a row in the language file. */
const _rowText = /^(\w+)Setting(?:Name|Description)$/;

await test("the settings share the rows of the list alone, and a row lies in one category", () => {
    const rows = RowsOf(RandomizerSettings);
    Assert.deepEqual(rows.filter(row => row.Settings.length > 1).map(row => row.Settings.map(setting => setting.Name)),
        _sharedRows);
    Assert.deepEqual(rows.map(row => row.Settings[0]?.Name), rows.map(row => row.Name));
    rows.forEach(row => {
        Assert.equal(new Set(row.Settings.map(setting => setting.Category)).size, 1, row.Name);
    });
});

await test("each row has a name and a description, and the language file has none without a row", () => {
    const names = RowsOf(RandomizerSettings).map(row => row.Name);
    names.forEach(name => {
        Assert.match(RowName(name, EnglishTexts), /\S[^:]$/, name);
        Assert.match(RowDescription(name, EnglishTexts), /\S/, name);
    });
    const described = Object.keys(EnglishTexts).flatMap(name => _rowText.exec(name)?.[1] ?? []);
    Assert.deepEqual([...new Set(described)], names);
    Assert.deepEqual(_newNames.map(([row]) => RowName(row, EnglishTexts)), _newNames.map(([, name]) => name));
});

await test("each control of a row with several has a name of its own, which follows that of the row", () => {
    RowsOf(RandomizerSettings).forEach(({ Name: name, Settings: settings }) => {
        const controls = settings.map(setting => ControlName(setting, EnglishTexts));
        Assert.equal(new Set(controls).size, controls.length, name);
        Assert.ok(settings.every(setting => (setting.Control === null) === (settings.length === 1)), name);
    });
    Assert.equal(AccessibleName(SettingNamed(RandomizerSettings, "GroupMin"), EnglishTexts),
        "Randomized Group Size: Minimum");
    Assert.equal(AccessibleName(SettingNamed(RandomizerSettings, "MultiBoss"), EnglishTexts),
        "Boss Groups Are All Bosses");
});

await test("each choice of a dropdown has a name", () => {
    RandomizerSettings.forEach(setting => {
        const names = setting.Choices?.map(choice => ChoiceName(setting, choice, EnglishTexts)) ?? [];
        Assert.deepEqual(names, setting.Choices ?? [], setting.Name);
    });
});

await test("a description keeps its paragraphs and the lines of its list", () => {
    const lines = RowDescription("WeightCustomMode", EnglishTexts).split("\n");
    Assert.deepEqual(lines.map(line => line.slice(0, 2)), ["De", "", "- ", "- "]);
});