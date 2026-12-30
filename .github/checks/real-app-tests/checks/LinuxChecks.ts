import Assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { closeSync, constants, openSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { LookFor } from "../driver/Waits.ts";
import { DropOn } from "./DroppedFile.ts";
import { OpenTab, WaitForText } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** Waits in the page until it draws no more, at most for a second. */
const _restOfFrames = `const end = performance.now() + 1000;
    for (let isDrawn = true; isDrawn && performance.now() < end;) {
        isDrawn = await new Promise(resolve => {
            requestAnimationFrame(() => { resolve(true); });
            setTimeout(resolve, 100, false);
        });
    }
    return "";`;

/** Opens the pipe for writing, or gives null while no program reads it. */
function WritingEnd(pipe: string): number | null {
    try {
        return openSync(pipe, constants.O_WRONLY | constants.O_NONBLOCK);
    } catch {
        return null;
    }
}

/** The checks of what only Linux has. */
export const LinuxChecks: readonly ICheck[] = [
    {
        Name: "Text from another program goes into the text box under the pointer, and a file there opens nothing",
        Kind: "Input",

        /** Drops a file and a text on the New Tab page. On Windows the host takes each drop, and the page gets none. */
        async Run(stage) {
            const app = await stage.NewPage();
            await DropOn(stage, app, { File: stage.OtherFile() }, "search-box");
            await DropOn(stage, app, { Text: "word" }, "tab-title");
            await DropOn(stage, app, { Text: "word" }, "search-box");
            await app.Until("the dropped text in the search box", () =>
                probe.All(".search-box").some(box => box instanceof HTMLInputElement && box.value === "word"));
            Assert.equal(await app.Page(() => probe.All("[role=tab]").length), 1, "the tabs");
        },
    },
    {
        Name: "A middle click closes a tab and pastes no marked text into the next page",
        Kind: "Input",

        /** Marks a text, which Linux pastes on a middle click, and closes the tab in front of it. */
        async Run(stage) {
            const app = await stage.NewPage();
            await app.Type("one");
            await WaitForText(app, "one");
            await app.Shortcut("a");
            await OpenTab(app);
            await app.Input({ Move: await app.Spot("[role=tab][aria-selected=true]") }, { Down: 2 }, { Up: 2 });
            await app.Until("one tab", () => probe.All("[role=tab]").length === 1);
            await app.Settled();
            await WaitForText(app, "one");
            await app.Type("two");
            await app.Until("the typed text alone", () => probe.All(".search-box").some(box =>
                box instanceof HTMLInputElement && ["two", "onetwo"].includes(box.value)));
        },
    },
    {
        Name: "A page that shows late also shows on a display with a scale of 2, in a window that fits the screen",
        Kind: "Apart",

        /** Holds the settings back, which the page needs to show anything, until WebKitGTK draws it no more. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const settings = Path.join(user.AppFolder, "Config", "Setup.json");
            const text = readFileSync(settings, "utf8");
            rmSync(settings);
            execFileSync("mkfifo", [settings]);
            const running = await stage.Launch(user, { GDK_SCALE: "2" });
            const end = await LookFor("a page that reads its settings", () => WritingEnd(settings));

            try {
                await running.Evaluate(_restOfFrames);
                writeFileSync(end, text);
            } finally {
                closeSync(end);
            }

            await running.Phase("UIShown");
            await new App(running).Until("a page that fits the screen", () =>
                innerWidth <= screen.availWidth && innerHeight <= screen.availHeight);
        },
    },
];