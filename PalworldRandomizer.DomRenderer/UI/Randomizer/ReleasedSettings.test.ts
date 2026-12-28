import Assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { parse } from "yaml";
import type { ISettingEntry, ISettingGroup } from "../../../PalworldRandomizer.Core/Metadata/Settings.yaml";
import { ReleasedSettings } from "./ReleasedSettings.ts";
import { SameJson } from "./SameJson.ts";
import type { SettingValues } from "./SettingValues.ts";

/**
 * A file of version 2.x and what the code of version 2.16.6 showed after it had read the file. That code wrote the
 * first file itself.
 */
interface IReleasedCase {
    /** What is special about the file. */
    readonly Name: string;

    /** The lines of the file. */
    readonly Text: readonly string[];

    /** The values that then differed from those of a first start, or null when the code refused the file. */
    readonly Changed: SettingValues | null;
}

/** The address of the file that lists the settings. */
const _settings = new URL("../../../PalworldRandomizer.Core/Metadata/Settings.yaml", import.meta.url).href;

/** The address of the file with the cases. */
const _cases = new URL("ReleasedSettingsCases.json", import.meta.url).href;

/** Whether the item of a group is the entry of a setting, by the fields that the tests need. */
function IsEntry(item: unknown): item is ISettingEntry {
    return typeof item === "object" && item !== null && "name" in item && typeof item.name === "string"
        && "type" in item && typeof item.type === "string" && "default" in item;
}

/** Whether the item of the file is a group with the entries of its settings. */
function IsGroup(item: unknown): item is ISettingGroup {
    return typeof item === "object" && item !== null && "category" in item && typeof item.category === "string"
        && "settings" in item && Array.isArray(item.settings) && item.settings.every(IsEntry);
}

/** Whether the item of the file is a case. */
function IsCase(item: unknown): item is IReleasedCase {
    return typeof item === "object" && item !== null && "Name" in item && typeof item.Name === "string"
        && "Text" in item && Array.isArray(item.Text) && "Changed" in item && typeof item.Changed === "object";
}

/** The items of the list in the file at the address. Fails when it has none or one that does not pass the check. */
async function ReadList<Item>(address: string, parseText: (text: string) => unknown,
    isItem: (item: unknown) => item is Item): Promise<readonly Item[]> {
    const file = parseText(await readFile(new URL(address), "utf8"));
    Assert.ok(Array.isArray(file));
    const items: readonly unknown[] = file;
    Assert.ok(items.length > 0 && items.every(isItem));
    return items;
}

/** The settings of the randomizer. */
async function ReadEntries(): Promise<readonly ISettingEntry[]> {
    const groups = await ReadList(_settings, text => parse(text), IsGroup);
    return groups.flatMap(group => group.settings);
}

/** The files of version 2.x, of which version 2.16.6 wrote the first one. */
function ReadCases(): Promise<readonly IReleasedCase[]> {
    return ReadList(_cases, text => JSON.parse(text), IsCase);
}

/** The values of the settings that the text holds. */
function ValuesIn(entries: readonly ISettingEntry[], text: string): SettingValues {
    return ReleasedSettings(entries.map(entry => ({ Name: entry.name, Type: entry.type })), text);
}

/** The values in the text that differ from those of a first start. */
function ChangedIn(entries: readonly ISettingEntry[], text: string): SettingValues {
    const first = new Map(entries.map(entry => [entry.name, entry.default] as const));
    return Object.fromEntries(Object.entries(ValuesIn(entries, text))
        .filter(([name, value]) => !SameJson(value, first.get(name))));
}

await test("each file of version 2.x gives what version 2.16.6 read in it, or is refused as it was then", async () => {
    const entries = await ReadEntries();
    const cases = await ReadCases();
    cases.forEach(({ Name: name, Text: lines, Changed: changed }) => {
        const text = lines.join("\r\n");

        if (changed === null) {
            Assert.throws(() => ValuesIn(entries, text), Error, name);
        } else {
            Assert.deepEqual(ChangedIn(entries, text), changed, name);
        }
    });
});

await test("the file that version 2.16.6 wrote holds each of the 116 settings that it showed", async () => {
    const [written] = await ReadCases();
    Assert.ok(written);
    Assert.ok(Object.keys(ValuesIn(await ReadEntries(), written.Text.join("\n"))).length >= 116);
});

await test("a refused file tells the value and its setting", async () => {
    const entries = await ReadEntries();
    Assert.throws(() => ValuesIn(entries, "{ \"SpawnListSize\": 5.5 }"),
        /It holds 5\.5 for SpawnListSize, which is no value of the type int\./);
});

await test("a value for a choice that is no text becomes one, which the correction then replaces", async () => {
    const entries = await ReadEntries();
    Assert.deepEqual(ValuesIn(entries, "{ \"OverflowFixMode\": null, \"LevelScaleMode\": 5 }"),
        { OverflowFixMode: "", LevelScaleMode: "5" });
});