import Assert from "node:assert/strict";
import { test } from "node:test";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import { MemoryStorage } from "../Settings/TestSettings.ts";
import { RandomizerCommands } from "./RandomizerCommands.ts";
import { ReadRandomizer } from "./ReadRandomizer.ts";
import type { SettingValues } from "./SettingValues.ts";
import { FirstValues, NewRules } from "./TestRandomizer.ts";

/** The start of each error about the saved settings, after the name of its text for the user. */
const _savedError = "RandomizerSettings.json RandomizerSettings.json";

/** The text of a file of version 2.x with a number and an option of its own. */
const _released = "{ \"SpawnListSize\": 7, \"MethodFull\": false, \"MethodNone\": true }";

/** The values that this file gives. */
const _releasedValues: SettingValues = { ...FirstValues, SpawnListSize: 7, MethodFull: false, MethodNone: true };

/**
 * Starts the settings with the storage and the text of the file of version 2.x, or null without that file. Returns
 * them with the list of what they report: the name of the text for the user and the error, and how each saving ends.
 */
async function Start(storage: ISettingsStorage,
    released: string | null = null): Promise<readonly [RandomizerCommands, readonly string[]]> {
    const told: string[] = [];
    const rules = NewRules();
    const releasedStorage = { Read: () => Promise.resolve(released) };
    const state = await ReadRandomizer(rules, storage, releasedStorage, (error, textName, fileName) => {
        told.push(`${textName} ${fileName} ${error.message}`);
    });
    return [new RandomizerCommands(state, storage, rules, {
        Fail: error => told.push(`Fail ${String(error)}`),
        Succeed: () => told.push("Succeed"),
    }), told];
}

/** Waits until the storage took or refused each change so far. */
function WaitForStorage(): Promise<void> {
    return new Promise(resolve => {
        setTimeout(resolve, 0);
    });
}

/** The settings that the newest of the texts holds. */
function SavedIn(texts: readonly string[]): unknown {
    return JSON.parse(texts.at(-1) ?? "");
}

/** The text with the values, as the app saves it. */
function TextOfState(isOn: boolean, values: object): string {
    return JSON.stringify({ AutoRestore: isOn, Values: values });
}

await test("a first start has the default values and the switch on, reports nothing and saves nothing", async () => {
    const texts: string[] = [];
    const [settings, told] = await Start(MemoryStorage(texts));
    Assert.deepEqual(settings.State.getState(), { AutoRestore: true, Values: FirstValues });
    await WaitForStorage();
    Assert.deepEqual([texts, told], [[], []]);
});

await test("a change shows at once, the first one saves all values, and the next start shows them", async () => {
    const texts: string[] = [];
    const [settings] = await Start(MemoryStorage(texts));
    settings.ChangeValue("SpawnListSize", 8);
    const expected = { AutoRestore: true, Values: { ...FirstValues, SpawnListSize: 8 } };
    Assert.deepEqual(settings.State.getState(), expected);
    await WaitForStorage();
    Assert.deepEqual(SavedIn(texts), expected);
    const [restarted, told] = await Start(MemoryStorage(texts));
    Assert.deepEqual(restarted.State.getState(), expected);
    Assert.deepEqual(told, []);
});

await test("a value or a switch that stays the same saves nothing", async () => {
    const texts: string[] = [];
    const [settings] = await Start(MemoryStorage(texts));
    settings.ChangeValue("SpawnListSize", 50);
    settings.ChangeValue("WeightCustom", [0, 60, 25]);
    settings.ChooseAutoRestore(true);
    await WaitForStorage();
    Assert.deepEqual(texts, []);
});

await test("changes that follow each other fast all reach the storage in their order", async () => {
    const texts: string[] = [];
    const [settings] = await Start(MemoryStorage(texts));
    [51, 52, 53].forEach(size => {
        settings.ChangeValue("SpawnListSize", size);
    });
    settings.ChangeValue("WeightCustom", [0, 1, 2]);
    settings.ChangeValue("SpawnListSize", 54);
    await WaitForStorage();
    Assert.deepEqual(SavedIn(texts), settings.State.getState());
    Assert.equal(settings.State.getState().Values.SpawnListSize, 54);
});

await test("while the switch is off, each start has the default values and the switch stays off", async () => {
    const texts: string[] = [];
    const [settings] = await Start(MemoryStorage(texts));
    settings.ChangeValue("SpawnListSize", 8);
    settings.ChooseAutoRestore(false);
    Assert.deepEqual(settings.State.getState().Values, { ...FirstValues, SpawnListSize: 8 });
    await WaitForStorage();
    const [second] = await Start(MemoryStorage(texts));
    Assert.deepEqual(second.State.getState(), { AutoRestore: false, Values: FirstValues });
    second.ChangeValue("WeightNightOnly", 2.5);
    await WaitForStorage();
    const [third, told] = await Start(MemoryStorage(texts));
    Assert.deepEqual(third.State.getState(), { AutoRestore: false, Values: FirstValues });
    Assert.deepEqual(told, []);
});

await test("turning the switch on saves all values that show, and none from before it was off", async () => {
    const texts = [TextOfState(false, { ...FirstValues, SpawnListSize: 8 })];
    const [settings] = await Start(MemoryStorage(texts));
    settings.ChangeValue("WeightNightOnly", 2.5);
    settings.ChooseAutoRestore(true);
    await WaitForStorage();
    const [restarted] = await Start(MemoryStorage(texts));
    Assert.deepEqual(restarted.State.getState(),
        { AutoRestore: true, Values: { ...FirstValues, WeightNightOnly: 2.5 } });
});

await test("the file of version 2.x gives the values at each start until the first change saves them all", async () => {
    const texts: string[] = [];
    await Start(MemoryStorage(texts), _released);
    const [settings, told] = await Start(MemoryStorage(texts), _released);
    Assert.deepEqual(settings.State.getState(), { AutoRestore: true, Values: _releasedValues });
    await WaitForStorage();
    Assert.deepEqual([texts, told], [[], []]);
    settings.ChangeValue("WeightNightOnly", 2.5);
    await WaitForStorage();
    const [restarted] = await Start(MemoryStorage(texts), "{ \"SpawnListSize\": 9 }");
    Assert.deepEqual(restarted.State.getState().Values, { ..._releasedValues, WeightNightOnly: 2.5 });
});

await test("the switch as the first change ends the use of the file of version 2.x too", async () => {
    const texts: string[] = [];
    const [settings] = await Start(MemoryStorage(texts), _released);
    settings.ChooseAutoRestore(false);
    await WaitForStorage();
    Assert.deepEqual(SavedIn(texts), { AutoRestore: false, Values: _releasedValues });
    const [restarted] = await Start(MemoryStorage(texts), _released);
    Assert.deepEqual(restarted.State.getState(), { AutoRestore: false, Values: FirstValues });
});

await test("saved settings that cannot be read are reported and replaced by the next change alone", async () => {
    for (const text of ["", "{", "null", "[]", "{}", "{ \"AutoRestore\": true, \"Values\": [] }"]) {
        const texts = [text];
        const [settings, told] = await Start(MemoryStorage(texts), _released);
        Assert.deepEqual(settings.State.getState(), { AutoRestore: true, Values: FirstValues }, text);
        Assert.equal(told.length, 1, text);
        Assert.ok(told[0]?.startsWith(`UnreadableRandomizerText ${_savedError} could not be read. `), text);
        Assert.deepEqual(texts, [text]);
        settings.ChangeValue("SpawnListSize", 8);
        await WaitForStorage();
        Assert.deepEqual(SavedIn(texts), { AutoRestore: true, Values: { ...FirstValues, SpawnListSize: 8 } }, text);
    }
});

await test("a wrong saved value is reported alone, and the next change replaces it", async () => {
    const texts = [TextOfState(true, { SpawnListSize: "8", WeightNightOnly: 2.5 })];
    const [settings, told] = await Start(MemoryStorage(texts));
    Assert.deepEqual(settings.State.getState().Values, { ...FirstValues, WeightNightOnly: 2.5 });
    Assert.deepEqual(told, [`WrongRandomizerText ${_savedError} holds wrong values: SpawnListSize "8".`]);
    settings.ChangeValue("WeightCustom", [0, 1, 2]);
    await WaitForStorage();
    const [, toldNext] = await Start(MemoryStorage(texts));
    Assert.deepEqual(toldNext, []);
});

await test("a wrong saved switch is reported and counts as on, and one that is off hides wrong values", async () => {
    const [settings, told] = await Start(MemoryStorage(["{ \"AutoRestore\": 0, \"Values\": {} }"]));
    Assert.equal(settings.State.getState().AutoRestore, true);
    Assert.match(told.join(), /AutoRestore 0\.$/);
    const [, toldWhileOff] = await Start(MemoryStorage([TextOfState(false, { SpawnListSize: "8" })]));
    Assert.deepEqual(toldWhileOff, []);
});

await test("a file of version 2.x that cannot be read is reported and leaves the default values", async () => {
    const [settings, told] = await Start(MemoryStorage(), "{ \"SpawnListSize\": 7, \"WeightNightOnly\": null }");
    Assert.deepEqual(settings.State.getState(), { AutoRestore: true, Values: FirstValues });
    Assert.equal(told.length, 1);
    Assert.match(told[0] ?? "", /^UnreadableReleasedText AutoSavedTemplate\.json AutoSavedTemplate\.json could not /);
});

await test("a refused read is reported, and the file of version 2.x does not count then", async () => {
    const storage: ISettingsStorage = { ...MemoryStorage(), Read: () => Promise.reject(new Error("refused")) };
    const [settings, told] = await Start(storage, _released);
    Assert.deepEqual(settings.State.getState().Values, FirstValues);
    Assert.deepEqual(told, [`UnreadableRandomizerText ${_savedError} could not be read. Error: refused`]);
});

await test("a change that is not saved stays and is reported, and the next one saves both", async () => {
    const texts = [TextOfState(true, FirstValues)];
    const storage = MemoryStorage(texts);
    const refusals = [new Error("full")];
    const [settings, told] = await Start({
        ...storage,

        /** Refuses the first change. */
        Change(change) {
            const refusal = refusals.pop();
            return refusal === undefined ? storage.Change(change) : Promise.reject(refusal);
        },
    });
    settings.ChangeValue("SpawnListSize", 8);
    await WaitForStorage();
    Assert.equal(settings.State.getState().Values.SpawnListSize, 8);
    Assert.equal(texts.length, 1);
    settings.ChangeValue("WeightNightOnly", 2.5);
    await WaitForStorage();
    Assert.deepEqual(told, ["Fail Error: full", "Succeed"]);
    const expected: SettingValues = { ...FirstValues, SpawnListSize: 8, WeightNightOnly: 2.5 };
    Assert.deepEqual(SavedIn(texts), { AutoRestore: true, Values: expected });
});

await test("a change keeps what another copy of the app saved, and an option replaces that of the copy", async () => {
    const storage = MemoryStorage([TextOfState(true, FirstValues)]);
    const [first] = await Start(storage);
    const [second] = await Start(storage);
    first.ChangeValue("SpawnListSize", 8);
    first.ChangeValue("MethodNone", true);
    await WaitForStorage();
    second.ChangeValue("MethodCustomSize", true);
    await WaitForStorage();
    const [third, told] = await Start(storage);
    Assert.deepEqual(third.State.getState().Values,
        { ...FirstValues, SpawnListSize: 8, MethodFull: false, MethodCustomSize: true });
    Assert.deepEqual(told, []);
});