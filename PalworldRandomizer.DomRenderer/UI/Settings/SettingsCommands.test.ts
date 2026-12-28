import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IDateSettings } from "../Dates/IDateSettings.ts";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import { ReadSettings } from "./SavedSettings.ts";
import { SettingsCommands } from "./SettingsCommands.ts";
import { SettingsName } from "./SettingsName.ts";
import { LanguagesOf, MemoryStorage, NewSettings, SavedText, WaitForStorage } from "./TestSettings.ts";

/** Starts the app with the storage, and returns its settings and the list of the errors it reports. */
async function Start(storage: ISettingsStorage): Promise<readonly [SettingsCommands, readonly unknown[]]> {
    const errors: unknown[] = [];
    const languages = LanguagesOf("en", "fr", "de");
    const settings = await ReadSettings(storage, languages, error => errors.push(error));
    return [new SettingsCommands(settings, storage, languages, error => errors.push(error)), errors];
}

/** The code of the language that the settings hold. */
function LanguageOf(settings: SettingsCommands): string {
    return settings.State.getState().Language;
}

/** The names of the errors that caused the reported ones. */
function CausesOf(errors: readonly unknown[]): readonly string[] {
    return errors.map(error => error instanceof Error && error.cause instanceof Error ? error.cause.name : "None");
}

await test("a first start is in English, reports no error and saves nothing", async () => {
    const texts: string[] = [];
    const [settings, errors] = await Start(MemoryStorage(texts));
    Assert.equal(LanguageOf(settings), "en");
    Assert.deepEqual(errors, []);
    Assert.deepEqual(texts, []);
});

await test("a chosen language is saved, and the next start reads it", async () => {
    const storage = MemoryStorage();
    const [settings] = await Start(storage);
    settings.ChooseLanguage("de");
    Assert.equal(LanguageOf(settings), "de");
    await WaitForStorage();
    const [restarted, errors] = await Start(storage);
    Assert.equal(LanguageOf(restarted), "de");
    Assert.deepEqual(errors, []);
});

await test("a saved language keeps the other settings that another copy of the app saved since the start", async () => {
    const texts = [SavedText("fr")];
    const [settings] = await Start(MemoryStorage(texts));
    texts.push(JSON.stringify({ Language: "fr", Other: [1] }));
    settings.ChooseLanguage("de");
    await WaitForStorage();
    Assert.deepEqual(JSON.parse(texts.at(-1) ?? ""), { Language: "de", Other: [1] });
});

await test("a start with a saved language and a change of it each tell the language, the change once", () => {
    const settings = NewSettings("fr");
    const told: string[] = [];
    settings.State.subscribe(({ Language: code }) => told.push(code));
    Assert.equal(settings.State.getState().Language, "fr");
    settings.ChooseLanguage("de");
    Assert.deepEqual(told, ["de"]);
});

await test("a language that is not listed cannot be chosen, and the language stays", async () => {
    const texts: string[] = [];
    const [settings] = await Start(MemoryStorage(texts));
    Assert.throws(() => {
        settings.ChooseLanguage("xx");
    }, /no language with the code xx/);
    await WaitForStorage();
    Assert.equal(LanguageOf(settings), "en");
    Assert.deepEqual(texts, []);
});

await test("settings that cannot be read are reported once and stay until the next change", async () => {
    const damaged = [["", "SyntaxError"], ["{", "SyntaxError"], ["null", "Error"], ["[]", "Error"]] as const;

    for (const [text, cause] of damaged) {
        const texts: string[] = [text];
        const [settings, errors] = await Start(MemoryStorage(texts));
        Assert.equal(LanguageOf(settings), "en");
        Assert.deepEqual(CausesOf(errors), [cause]);
        Assert.deepEqual(texts, [text]);
        settings.ChooseLanguage("de");
        await WaitForStorage();
        Assert.deepEqual(texts, [text, SavedText("de")]);
    }
});

await test("a saved language that is not listed is reported, and saved settings without one are not", async () => {
    for (const [text, count] of [[SavedText("xx"), 1], [JSON.stringify({ Language: 1 }), 1], ["{}", 0]] as const) {
        const [settings, errors] = await Start(MemoryStorage([text]));
        Assert.equal(LanguageOf(settings), "en");
        Assert.equal(errors.length, count);
    }
});

await test("a refused read and a refused change are each reported, and the chosen language stays", async () => {
    const [settings, errors] = await Start({
        Read: () => Promise.reject(new TypeError("refused")),
        Change: () => Promise.reject(new RangeError("refused")),
    });
    settings.ChooseLanguage("de");
    settings.ChooseLanguage("fr");
    await WaitForStorage();
    Assert.equal(LanguageOf(settings), "fr");
    Assert.deepEqual(CausesOf(errors), ["TypeError", "None", "None"]);
});

await test("the version of the game is saved once, and the next start reads it", async () => {
    const texts: string[] = [];
    const [settings] = await Start(MemoryStorage(texts));
    Assert.equal(settings.State.getState().GameVersion, "");
    settings.NoteGameVersion("1.1");
    settings.NoteGameVersion("1.1");
    await WaitForStorage();
    Assert.equal(texts.length, 1);
    const [restarted, errors] = await Start(MemoryStorage(texts));
    Assert.equal(restarted.State.getState().GameVersion, "1.1");
    Assert.deepEqual(errors, []);
});

await test("a saved game version that is no text is reported and counts as none", async () => {
    const [settings, errors] = await Start(MemoryStorage([JSON.stringify({ GameVersion: 1 })]));
    Assert.equal(settings.State.getState().GameVersion, "");
    Assert.deepEqual(errors.map(String), [`Error: ${SettingsName} holds a game version that is no text: 1.`]);
});

await test("chosen settings about dates are saved, and the next start reads them", async () => {
    const storage = MemoryStorage();
    const [settings] = await Start(storage);
    const chosen: IDateSettings =
        { DateOrder: "DayMonthYear", Clock: "TwentyFourHours", DateSeparator: "Hyphen", FileDateFormat: "yyyy-MM-dd" };
    settings.ChooseDates({ DateOrder: chosen.DateOrder });
    settings.ChooseDates({ Clock: chosen.Clock, DateSeparator: chosen.DateSeparator });
    settings.ChooseDates({ FileDateFormat: chosen.FileDateFormat });
    await WaitForStorage();
    const [restarted, errors] = await Start(storage);
    Assert.deepEqual(restarted.State.getState(), { Language: "en", GameVersion: "", ...chosen });
    Assert.deepEqual(errors, []);
});

await test("a clock that follows the language again does so at the next start, which reports nothing", async () => {
    const storage = MemoryStorage();
    const [settings] = await Start(storage);
    settings.ChooseDates({ DateOrder: "DayMonthYear", Clock: "TwentyFourHours" });
    settings.ChooseDates({ Clock: null });
    await WaitForStorage();
    const [restarted, errors] = await Start(storage);
    const { DateOrder: order, Clock: clock } = restarted.State.getState();
    Assert.deepEqual([order, clock], ["DayMonthYear", null]);
    Assert.deepEqual(errors, []);
});

await test("a date format that is not good cannot be chosen, and nothing changes", async () => {
    const texts: string[] = [];
    const [settings] = await Start(MemoryStorage(texts));
    const before = settings.State.getState();
    Assert.throws(() => {
        settings.ChooseDates({ Clock: "TwelveHours", FileDateFormat: "HH:mm" });
    }, /The date format "HH:mm" gives names that not every system allows/);
    await WaitForStorage();
    Assert.deepEqual(settings.State.getState(), before);
    Assert.deepEqual(texts, []);
});

await test("an unknown saved setting about dates is reported once and has its first value", async () => {
    const saved = JSON.stringify({ Clock: "Sundial", DateSeparator: "Hyphen" });
    const [settings, errors] = await Start(MemoryStorage([saved]));
    Assert.equal(settings.State.getState().Clock, null);
    Assert.equal(settings.State.getState().DateSeparator, "Hyphen");
    Assert.deepEqual(errors.map(String), [`Error: ${SettingsName} holds an unknown Clock: "Sundial".`]);
});