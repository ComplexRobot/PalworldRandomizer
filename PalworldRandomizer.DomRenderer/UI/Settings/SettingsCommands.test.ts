import Assert from "node:assert/strict";
import { test } from "node:test";
import { PageStorage } from "./PageStorage.ts";
import { SettingsCommands } from "./SettingsCommands.ts";
import { LanguagesOf, MemoryStorage, NewSettings, SavedText } from "./TestSettings.ts";

/** Starts the app with the entries in its storage, and returns its settings and the list of the errors it reports. */
function Start(entries: Map<string, string>): readonly [SettingsCommands, readonly unknown[]] {
    const errors: unknown[] = [];
    const settings = new SettingsCommands(MemoryStorage(entries), LanguagesOf("en", "fr", "de"),
        error => errors.push(error));
    return [settings, errors];
}

/** The code of the language that the settings hold. */
function LanguageOf(settings: SettingsCommands): string {
    return settings.State.getState().Language;
}

await test("a first start is in English, reports no error and saves nothing", () => {
    const entries = new Map<string, string>();
    const [settings, errors] = Start(entries);
    Assert.equal(LanguageOf(settings), "en");
    Assert.deepEqual(errors, []);
    Assert.equal(entries.size, 0);
});

await test("a chosen language is saved under the key of the settings, and the next start reads it", () => {
    const entries = new Map<string, string>();
    const [settings] = Start(entries);
    settings.ChooseLanguage("de");
    Assert.equal(LanguageOf(settings), "de");
    Assert.deepEqual([...entries.keys()], ["Palworld-Randomizer/Config/Setup.json"]);
    const [restarted, errors] = Start(entries);
    Assert.equal(LanguageOf(restarted), "de");
    Assert.deepEqual(errors, []);
});

await test("a start with a saved language and a change of it each tell the language, the change once", () => {
    const settings = NewSettings("fr");
    const told: string[] = [];
    settings.State.subscribe(({ Language: code }) => told.push(code));
    Assert.equal(settings.State.getState().Language, "fr");
    settings.ChooseLanguage("de");
    Assert.deepEqual(told, ["de"]);
});

await test("a language that is not listed cannot be chosen, and the language stays", () => {
    const entries = new Map<string, string>();
    const [settings] = Start(entries);
    Assert.throws(() => {
        settings.ChooseLanguage("xx");
    }, /no language with the code xx/);
    Assert.equal(LanguageOf(settings), "en");
    Assert.equal(entries.size, 0);
});

await test("settings that cannot be read are reported once, and the app starts in English", () => {
    const [settings, errors] = Start(new Map([["Palworld-Randomizer/Config/Setup.json", "{"]]));
    Assert.equal(LanguageOf(settings), "en");
    Assert.equal(errors.length, 1);
    Assert.ok(errors[0] instanceof SyntaxError);
});

await test("saved settings without a language start the app in English", () => {
    const saved = SavedText("de").replace(JSON.stringify("de"), "1");
    const [settings, errors] = Start(new Map([["Palworld-Randomizer/Config/Setup.json", saved]]));
    Assert.equal(LanguageOf(settings), "en");
    Assert.deepEqual(errors, []);
});

await test("a write that the browser refuses is reported, and the chosen language stays", () => {
    const refusal = new Error("refused");
    const errors: unknown[] = [];
    const page: Pick<Window, "localStorage"> = {
        localStorage: {
            getItem: () => null,

            /** Refuses the write. */
            setItem() {
                throw refusal;
            },
            removeItem: () => undefined,
            clear: () => undefined,
            key: () => null,
            length: 0,
        },
    };
    const storage = PageStorage(page, error => errors.push(error));
    const settings = new SettingsCommands(storage, LanguagesOf("en", "de"), error => errors.push(error));
    settings.ChooseLanguage("de");
    Assert.deepEqual(errors, [refusal]);
    Assert.equal(LanguageOf(settings), "de");
});