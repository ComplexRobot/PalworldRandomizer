import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Texts } from "../Texts/Texts.ts";
import type { ILanguage } from "./ILanguage.ts";
import { CurrentLanguage, type LanguageTexts, TextsIn } from "./LanguageTexts.ts";

/** German, the first of the languages of the tests. */
const _german: ILanguage = { code: "de", country: "DE", name: "Deutsch" };

/** English, the second one. */
const _english: ILanguage = { code: "en", country: "US", name: "English" };

/** The texts of both languages, of which German lacks one. */
const _texts: LanguageTexts = Object.fromEntries<Texts>([
    ["de", { Greeting: "Hallo" }],
    ["en", { Greeting: "Hello", OnlyEnglish: "Only in English" }],
]);

await test("the current language is that of the code, and English for a code that the list does not hold", () => {
    Assert.equal(CurrentLanguage([_german, _english], "de"), _german);
    Assert.equal(CurrentLanguage([_german, _english], "xx"), _english);
});

await test("a list without English has no language for a code that it does not hold", () => {
    Assert.throws(() => CurrentLanguage([_german], "xx"), /holds no English/);
});

await test("the texts are those of the language, and English ones where it lacks them or has no file", () => {
    Assert.deepEqual(TextsIn(_texts, "de"), { Greeting: "Hallo", OnlyEnglish: "Only in English" });
    Assert.deepEqual(TextsIn(_texts, "fr"), _texts.en);
});