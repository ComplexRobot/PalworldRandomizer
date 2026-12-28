import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import type { IUIHost } from "../Host/IUIHost.js";
import { TestHost } from "../Host/TestHost.ts";
import { StorageKey } from "../Settings/PageStorage.ts";
import { MemoryStorage } from "../Settings/TestSettings.ts";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import { StartRandomizer } from "./StartRandomizer.ts";
import { FirstValues, NewRules } from "./TestRandomizer.ts";

/** What a start gives a test. */
interface IStartedRandomizer {
    /** The settings of the randomizer. */
    readonly Settings: IRandomizerCommands;

    /** The texts of the errors that the host got. */
    readonly Errors: readonly string[];

    /** The title and the text of each toast that stays until the user closes it. */
    readonly Messages: () => readonly (readonly [string, string])[];
}

/** The key of the settings of the randomizer in the storage of the page. */
const _key = StorageKey("RandomizerSettings.json");

/** The title of the messages about settings that could not be read. */
const _unreadTitle = "Settings could not be read";

/** The message about saved settings that could not be read. */
const _unreadable: readonly [string, string] = [_unreadTitle,
    "RandomizerSettings.json could not be read. The randomizer settings have their default values."];

/** The message about wrong values among the saved ones. */
const _wrong: readonly [string, string] = [_unreadTitle,
    "RandomizerSettings.json holds wrong values. Their settings show good ones, and the others show yours."];

/** The message about a file of version 2.x that could not be read. */
const _unreadableReleased: readonly [string, string] = [_unreadTitle,
    "AutoSavedTemplate.json of version 2.x could not be read. The randomizer settings have their default values."];

/** The message about changes that could not be saved. */
const _unsaved: readonly [string, string] = ["Settings could not be saved",
    "RandomizerSettings.json could not be saved. The page shows your values until the next start."];

/** Starts the settings of a host with the changes. */
async function Start(changes: Partial<Omit<IUIHost, "GameFiles">> = {}): Promise<IStartedRandomizer> {
    const errors: string[] = [];
    const toasts = new ToastCommands();
    const settings = await StartRandomizer(TestHost({ ReportError: text => errors.push(text), ...changes }), toasts,
        NewRules());
    return {
        Settings: settings,
        Errors: errors,
        Messages: () => toasts.State.getState().Toasts.filter(toast => toast.Important)
            .map(toast => [toast.Title(EnglishTexts), toast.Text(EnglishTexts)] as const),
    };
}

/** Gives a setting the value and waits until the storage took or refused it. */
async function Change(settings: IRandomizerCommands, value: number): Promise<void> {
    settings.ChangeValue("SpawnListSize", value);
    await new Promise(resolve => {
        setTimeout(resolve);
    });
}

afterEach(() => {
    window.localStorage.clear();
});

await test("the page keeps the settings in an entry of its own, and good ones show no message", async () => {
    const first = await Start();
    await Change(first.Settings, 8);
    Assert.equal(window.localStorage.length, 1);
    Assert.match(window.localStorage.getItem(_key) ?? "", /"SpawnListSize": 8/);
    const second = await Start();
    Assert.equal(second.Settings.State.getState().Values.SpawnListSize, 8);
    Assert.deepEqual([...first.Messages(), ...second.Messages(), ...first.Errors, ...second.Errors], []);
});

await test("the storage of a host takes the place of that of the page", async () => {
    window.localStorage.setItem(_key, "{");
    const texts: string[] = [];
    const { Settings: settings, Messages: messages } = await Start({ RandomizerSettings: MemoryStorage(texts) });
    await Change(settings, 8);
    Assert.equal(texts.length, 1);
    Assert.deepEqual(messages(), []);
    Assert.equal(window.localStorage.getItem(_key), "{");
});

await test("damaged settings show a message that tells of the default values, and are logged", async () => {
    window.localStorage.setItem(_key, "{");
    const { Settings: settings, Errors: errors, Messages: messages } = await Start();
    Assert.deepEqual(settings.State.getState().Values, FirstValues);
    Assert.deepEqual(messages(), [_unreadable]);
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /^Error: RandomizerSettings\.json could not be read\. SyntaxError: /);
});

await test("a wrong saved value shows a message that tells of the others", async () => {
    window.localStorage.setItem(_key, "{ \"AutoRestore\": true, \"Values\": { \"SpawnListSize\": \"8\" } }");
    const { Errors: errors, Messages: messages } = await Start();
    Assert.deepEqual(messages(), [_wrong]);
    Assert.equal(errors.length, 1);
});

await test("a file of version 2.x that cannot be read shows a message that names it", async () => {
    const released = { Read: () => Promise.resolve("{ \"SpawnListSize\": null }") };
    const { Settings: settings, Errors: errors, Messages: messages } = await Start({ ReleasedSettings: released });
    Assert.deepEqual(settings.State.getState().Values, FirstValues);
    Assert.deepEqual(messages(), [_unreadableReleased]);
    Assert.equal(errors.length, 1);
});

await test("a blocked storage is logged, and shows a message only when .NET is not blocked too", async () => {
    const blocked: ISettingsStorage = {
        ...MemoryStorage(), Read: () => Promise.reject(new DOMException("Access is denied.", "SecurityError")),
    };
    const silent = await Start({ RandomizerSettings: blocked, DotNet: "Blocked" });
    Assert.deepEqual(silent.Messages(), []);
    Assert.equal(silent.Errors.length, 1);
    Assert.deepEqual((await Start({ RandomizerSettings: blocked })).Messages(), [_unreadable]);
});

await test("changes that are not saved show one message, which closes once a later change saves them", async () => {
    const texts: string[] = [];
    const storage = MemoryStorage(texts);
    const refusals = ["first", "second"];
    const { Settings: settings, Errors: errors, Messages: messages } = await Start({
        RandomizerSettings: {
            ...storage,

            /** Refuses the first two changes. */
            Change(change) {
                const refusal = refusals.shift();
                return refusal === undefined ? storage.Change(change) : Promise.reject(new Error(refusal));
            },
        },
    });
    await Change(settings, 8);
    await Change(settings, 9);
    Assert.equal(settings.State.getState().Values.SpawnListSize, 9);
    Assert.deepEqual(messages(), [_unsaved]);
    Assert.equal(errors.length, 2);
    Assert.match(errors[0] ?? "", /^Error: first/);
    await Change(settings, 10);
    Assert.deepEqual(messages(), []);
    Assert.match(texts.at(-1) ?? "", /"SpawnListSize": 10/);
});