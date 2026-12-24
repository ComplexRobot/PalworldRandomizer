import Assert from "node:assert/strict";
import { test } from "node:test";
import { MatchingPages } from "./MatchingPages.ts";

/** The titles of the pages in English. */
const _english = {
    RandomizerSettingsPageName: "Pal Spawn Randomizer Settings",
    RandomizerGeneratePageName: "Pal Spawn Randomizer Generate",
    SpawnEditorPageName: "Pal Spawn Editor",
    SettingsPageName: "Settings",
} as const;

/** The titles of the pages in German. */
const _german = {
    RandomizerSettingsPageName: "Pal-Spawn-Randomizer: Einstellungen",
    RandomizerGeneratePageName: "Pal-Spawn-Randomizer: Erzeugen",
    SpawnEditorPageName: "Pal-Spawn-Editor",
    SettingsPageName: "Einstellungen",
} as const;

await test("a search in any case keeps the pages whose title holds the text, in their order", () => {
    Assert.deepEqual(MatchingPages("sEtTiNgS", _english), ["RandomizerSettings", "Settings"]);
    Assert.deepEqual(MatchingPages("randomizer", _english), ["RandomizerSettings", "RandomizerGenerate"]);
});

await test("an empty search keeps every page, and a text that no title holds keeps none", () => {
    Assert.deepEqual(MatchingPages("", _english),
        ["RandomizerSettings", "RandomizerGenerate", "SpawnEditor", "Settings"]);
    Assert.deepEqual(MatchingPages("no such page", _english), []);
});

await test("spaces before and after the search text do not count, and one inside it does", () => {
    Assert.deepEqual(MatchingPages(" editor  ", _english), ["SpawnEditor"]);
    Assert.deepEqual(MatchingPages("  ", _english), MatchingPages("", _english));
    Assert.deepEqual(MatchingPages("edi tor", _english), []);
});

await test("the search goes by the titles in the language of the texts", () => {
    Assert.deepEqual(MatchingPages("settings", _german), []);
    Assert.deepEqual(MatchingPages("einstellungen", _german), ["RandomizerSettings", "Settings"]);
});

await test("the search ignores the letter case under the rules of a Turkish system", context => {
    Assert.notEqual("EDITOR".toLocaleLowerCase("tr"), "editor");
    context.mock.method(String.prototype, "toLocaleLowerCase", () => "the rules of the system");
    context.mock.method(String.prototype, "toLocaleUpperCase", () => "the rules of the system");
    Assert.deepEqual(MatchingPages("EDITOR", _english), ["SpawnEditor"]);
});