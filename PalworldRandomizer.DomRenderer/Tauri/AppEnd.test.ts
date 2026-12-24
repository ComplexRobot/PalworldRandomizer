import Assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { parse } from "yaml";
import type { Texts } from "../UI/Texts/Texts.ts";
import { EndText, ShowEnd, ShowFailedStart } from "./AppEnd.ts";
import type { IMessage } from "./IMessage.js";

/** The address of the language file with the English texts. */
const _english = new URL("../../PalworldRandomizer.Core/Metadata/Locales/en.yml", import.meta.url).href;

/** The last sentence that the user reads about the end of the process. */
const _help = "Start Palworld Randomizer again.";

/** The English texts of the language file. */
async function EnglishTexts(): Promise<Texts> {
    const file: unknown = parse(await readFile(new URL(_english), "utf8"));
    Assert.ok(typeof file === "object" && file !== null);
    return Object.fromEntries(Object.entries(file).map(([name, text]) => [name, String(text)] as const));
}

/** The heading and the text that the user reads in English when the function shows its message. */
async function ShownBy(show: (message: IMessage) => void): Promise<readonly string[]> {
    const texts = await EnglishTexts();
    const shown: string[] = [];
    show({
        /** Notes what the user reads. */
        Show(heading, text) {
            shown.push(heading(texts), text(texts));
        },
    });
    return shown;
}

/** The heading and the text that the user reads about the end of the process. */
function ShownFor(end: TerminatedPayload): Promise<readonly string[]> {
    return ShownBy(message => {
        ShowEnd(message, end);
    });
}

await test("the text for the error log tells the exit code and holds the whole crash", () => {
    const crash = "Unhandled exception. System.TypeLoadException: planted\r\n   at Program.Main()\r\n";
    Assert.equal(EndText({ code: 134, signal: null }, crash),
        `The .NET program of the app ended with the exit code 134.\n${crash.trimEnd()}`);
});

await test("the text for the error log tells the signal that ended the process, and no exit code", () => {
    Assert.equal(EndText({ code: null, signal: 9 }, ""), "The .NET program of the app was ended by the signal 9.");
});

await test("the user reads the exit code of a process that ended, or the signal that ended it", async () => {
    const part = "The part of the app that works on the game files";
    Assert.deepEqual(await ShownFor({ code: 134, signal: null }),
        ["Palworld Randomizer stopped", `${part} ended with the exit code 134. ${_help}`]);
    Assert.deepEqual(await ShownFor({ code: null, signal: 9 }),
        ["Palworld Randomizer stopped", `${part} was ended by the signal 9. ${_help}`]);
});

await test("the user reads that the app did not start, and the error", async () => {
    const shown = await ShownBy(message => {
        ShowFailedStart(message, "planted");
    });
    Assert.deepEqual(shown, ["Palworld Randomizer did not start", "planted"]);
});