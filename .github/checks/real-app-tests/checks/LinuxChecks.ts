// X11, the window managers and WebKitGTK paste the marked text, scale the display and keep the panels free. A test of
// the logic has none of them.
import Assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { closeSync, constants, openSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import { App } from "../driver/App.ts";
import { HasCode } from "../driver/HasCode.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import { LookFor } from "../driver/Waits.ts";
import { StartSize } from "../driver/WindowSizes.ts";
import { LinuxApp } from "../linux/LinuxApp.ts";
import { DropOn } from "./DroppedFile.ts";
import { OpenTab, WaitForText } from "./PageSteps.ts";

/** The rows that a panel at the bottom takes, which leave less than the usual height. */
const _panelRows = 160;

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
    } catch (error: unknown) {
        if (HasCode(error, "ENXIO")) {
            return null;
        }

        throw error;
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

        /** Marks a text in the second tab, which Linux pastes on a middle click, and closes that tab. */
        async Run(stage) {
            const app = await stage.NewPage();
            await OpenTab(app);
            await app.Type("one");
            await WaitForText(app, "one");
            await app.Shortcut("a");
            // A paste over the marked text would leave the same text.
            await app.Keys("Right");
            await app.Input({ Move: await app.Spot(".search-box") }, { Down: 2 }, { Up: 2 });
            await WaitForText(app, "oneone");
            await app.Shortcut("a");
            await app.Input({ Move: await app.Spot("[role=tab][aria-selected=true]") }, { Down: 2 }, { Up: 2 });
            await app.Until("one tab", () => probe.All("[role=tab]").length === 1);
            const box = await app.Spot(".search-box");
            await app.Input({ Move: box });
            await app.HeardMove(box);
            await WaitForText(app, "");
            await app.Type("two");
            await WaitForText(app, "two");
        },
    },
    {
        Name: "A page that shows late also shows on a display with a scale of 2, in a window that fits the screen",
        Kind: "Apart",

        /** Holds the settings back, which the page needs to show anything, until WebKitGTK draws it no more. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const settings = Path.join(user.AppFolder, "Config", SettingsName);
            const text = readFileSync(settings, "utf8");
            rmSync(settings);
            execFileSync("mkfifo", [settings], { timeout: Limits.Step });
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
    {
        Name: "The app opens between the panels of the desktop, also when they leave less room than its usual size",
        Kind: "Window",

        /** Has the window of a first app keep a part of the screen free, as a panel does. */
        async Run(stage) {
            const panel = await stage.Launch(stage.NewUserWithFiles());
            await stage.Use(panel);

            if (!(panel instanceof LinuxApp)) {
                throw new TypeError("This check needs Linux.");
            }

            const free = await panel.KeepBottomFree(_panelRows);
            const app = await stage.Start(stage.NewUserWithFiles());
            const { Left: left, Top: top, Width: width, Height: height } = app.System.State;
            const wide = await app.Page(() => screen.width);
            Assert.ok(free < StartSize[1], `a free height of ${String(free)}`);
            Assert.deepEqual([left, top, width, height], [(wide - StartSize[0]) / 2, 0, StartSize[0], free],
                "the window");
        },
    },
];