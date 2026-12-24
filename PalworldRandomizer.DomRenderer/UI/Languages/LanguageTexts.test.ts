import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Texts } from "../Texts/Texts.ts";
import type { ILanguage } from "./ILanguage.ts";
import { CurrentLanguage, type LanguageTexts, TextsIn, TextsLanguage } from "./LanguageTexts.ts";

/** German, the one language of a list without English. */
const _german: ILanguage = { code: "de", country: "DE", name: "Deutsch" };

/** The texts of German and English, of which German lacks one. */
const _texts: LanguageTexts = Object.fromEntries<Texts>([
    ["de", { Greeting: "Hallo" }],
    ["en", { Greeting: "Hello", OnlyEnglish: "Only in English" }],
]);

await test("a list without English has no language for a code that it does not hold", () => {
    Assert.throws(() => CurrentLanguage([_german], "xx"), /holds no English/);
});

await test("the texts are those of the language, and English ones where it lacks them or has no file", () => {
    Assert.deepEqual(TextsIn(_texts, "de"), { Greeting: "Hallo", OnlyEnglish: "Only in English" });
    Assert.deepEqual(TextsIn(_texts, "fr"), _texts.en);
});

await test("the language of the texts is that of the code, and English for a language without a file", () => {
    Assert.equal(TextsLanguage(_texts, "de"), "de");
    Assert.equal(TextsLanguage(_texts, "fr"), "en");
});