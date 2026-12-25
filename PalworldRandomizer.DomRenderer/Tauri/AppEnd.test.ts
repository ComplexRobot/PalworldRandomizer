import Assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { parse } from "yaml";
import type { Texts } from "../UI/Texts/Texts.ts";
import { ToastCommands } from "../UI/Toasts/ToastCommands.ts";
import { EndText, ShowEnd, ShowFailedStart } from "./AppEnd.ts";
import type { IMessage } from "./IMessage.js";

/** The address of the language file with the English texts. */
const _english = new URL("../../PalworldRandomizer.Core/Metadata/Locales/en.yml", import.meta.url).href;

/** What the user reads before the cause. */
const _help = "The rest still works. Close the app and open it again to work on the game files. Cause: ";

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

/** The title and the text of each important toast that tells the user about the end of the process. */
async function ShownFor(end: TerminatedPayload): Promise<readonly string[]> {
    const texts = await EnglishTexts();
    const toasts = new ToastCommands();
    ShowEnd(toasts, end);
    return toasts.State.getState().Toasts.filter(toast => toast.Important)
        .flatMap(toast => [toast.Title(texts), toast.Text(texts)]);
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
    const title = "The app cannot work on the game files";
    Assert.deepEqual(await ShownFor({ code: 134, signal: null }),
        [title, `${_help}The program for this work ended with the exit code 134.`]);
    Assert.deepEqual(await ShownFor({ code: null, signal: 9 }),
        [title, `${_help}The program for this work was ended by the signal 9.`]);
});

await test("the user reads that the app did not start, and the error", async () => {
    const shown = await ShownBy(message => {
        ShowFailedStart(message, "planted");
    });
    Assert.deepEqual(shown, ["Palworld Randomizer did not start", "planted"]);
});