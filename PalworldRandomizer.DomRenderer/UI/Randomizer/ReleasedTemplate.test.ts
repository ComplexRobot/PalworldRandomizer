import Assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { parse } from "yaml";
import { ReleasedTemplate } from "./ReleasedTemplate.ts";
import { SameJson } from "./SameJson.ts";
import type { SettingType } from "./SettingType.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The part of an entry of Settings.yaml that the tests need. */
declare interface ISettingEntry {
    /** The internal name of the setting. */
    readonly name: string;

    /** The kind of its value. */
    readonly type: SettingType;

    /** Its value at a first start. */
    readonly default: SettingValue;
}

/**
 * A file of version 2.x and what the code of version 2.16.6 showed after it had read the file. That code wrote the
 * first file itself.
 */
interface ITemplateCase {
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
const _cases = new URL("ReleasedTemplates.json", import.meta.url).href;

/** Whether the file lists entries of settings. */
function HoldsEntries(file: unknown): file is readonly ISettingEntry[] {
    return Array.isArray(file) && file.length > 0;
}

/** Whether the file lists cases. */
function HoldsCases(file: unknown): file is readonly ITemplateCase[] {
    return Array.isArray(file) && file.length > 0;
}

/** The settings of the randomizer. */
async function ReadEntries(): Promise<readonly ISettingEntry[]> {
    const file: unknown = parse(await readFile(new URL(_settings), "utf8"));
    Assert.ok(HoldsEntries(file));
    return file;
}

/** The files of version 2.x, of which version 2.16.6 wrote the first one. */
async function ReadCases(): Promise<readonly ITemplateCase[]> {
    const file: unknown = JSON.parse(await readFile(new URL(_cases), "utf8"));
    Assert.ok(HoldsCases(file));
    return file;
}

/** The values of the settings that the text holds. */
function ValuesIn(entries: readonly ISettingEntry[], text: string): SettingValues {
    return ReleasedTemplate(entries.map(entry => ({ Name: entry.name, Type: entry.type })), text);
}

/** The values in the text that differ from those of a first start, or null when the text is refused. */
function ChangedIn(entries: readonly ISettingEntry[], text: string): SettingValues | null {
    const first = new Map(entries.map(entry => [entry.name, entry.default] as const));

    try {
        return Object.fromEntries(Object.entries(ValuesIn(entries, text))
            .filter(([name, value]) => !SameJson(value, first.get(name))));
    } catch {
        return null;
    }
}

await test("each file of version 2.x gives what version 2.16.6 read in it, or is refused as it was then", async () => {
    const entries = await ReadEntries();

    for (const { Name: name, Text: lines, Changed: changed } of await ReadCases()) {
        Assert.deepEqual(ChangedIn(entries, lines.join("\r\n")), changed, name);
    }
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