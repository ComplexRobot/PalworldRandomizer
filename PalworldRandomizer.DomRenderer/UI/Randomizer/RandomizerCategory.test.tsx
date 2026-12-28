import Assert from "node:assert/strict";
import { test } from "node:test";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { CategoryTitle } from "../Settings/CategoryRules.ts";
import { RandomizerCategories } from "./RandomizerCategory.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";

await test("no two groups of settings have the same category", () => {
    Assert.deepEqual([...new Set(RandomizerCategories)], RandomizerCategories);
});

await test("each category has a title and a setting", () => {
    RandomizerCategories.forEach(category => {
        Assert.match(CategoryTitle(category, EnglishTexts), /\S/, category);
        Assert.ok(RandomizerSettings.some(setting => setting.Category === category), category);
    });
});

await test("the category exists to which the page adds the switch for the next start", () => {
    Assert.ok(RandomizerCategories.includes("AdditionalSettings"));
});