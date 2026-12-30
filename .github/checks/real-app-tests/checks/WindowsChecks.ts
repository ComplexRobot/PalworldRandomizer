import Assert from "node:assert/strict";
import { existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { InputStep } from "../driver/InputStep.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import type { UserData } from "../driver/UserData.ts";
import { LookFor } from "../driver/Waits.ts";
import { RunScript } from "../windows/RunScript.ts";
import { WindowsApp } from "../windows/WindowsApp.ts";
import { DotNetProgram, ProcessesOf } from "./AppProcesses.ts";
import { BoxOf, DropFile, RefusedFiles } from "./DroppedFile.ts";
import { CloseToasts, GameVersion, LaterVersion, LoadedStatus, OpenDialog, OpenSetup, PressInPage, WaitForFiles,
    WaitForNoDialog, WaitForStatus } from "./PageSteps.ts";
import { WindowMoves } from "./WindowMoves.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The numbers by which a window tells Windows that the pointer is on its maximize button and on its top edge. */
const _maximizeButton = 9;
const _topEdge = 12;

/** The class of the window that holds the snap layouts, and how far below the button the test looks for it. */
const _snapLayouts = { Class: "Xaml_WindowedPopupClass", Distance: 100 } as const;

/** How far below the top of the window a point lies in the maximize button of the window and of the maximized one. */
const _sharedDepth = 14;

/** The scale of the display one step above the usual one, as the step and as a factor. */
const _largeDisplay = { Step: 1, Scale: 1.25 } as const;

/** The text size that a test chooses, as a factor. */
const _largeText = 1.5;

/** A file on a server that does not answer. Windows looks for such a server for about 21 seconds. */
const _unansweredFile = "\\\\192.0.2.1\\share\\Pal-Windows.pak";

/** The file of the .NET program that the app writes at its first start. */
const _programFile = "PalworldRandomizer.AppProcess.exe";

/** What Setup says while the app loads the files. */
const _loading = "Loading the game data.";

/** What the error log says about a file that the app cannot remove. */
const _notRemoved = "The app cannot remove";

/** What it says without WebView2. */
const _noWebView = "Could not find the webview runtime";

/** The app with what only Windows offers. */
function OnWindows(app: App): WindowsApp {
    if (!(app.System instanceof WindowsApp)) {
        throw new TypeError("This check needs Windows.");
    }

    return app.System;
}

/** Three points at the left, in the middle and at the right of the maximize button, and then three beside it. */
async function PointsAtMaximize(app: App): Promise<readonly (readonly [number, number])[]> {
    const box = await app.Until("the maximize button", () => {
        const { left, right, bottom, height } = probe.All(".window-button")[1]?.getBoundingClientRect()
            ?? new DOMRect();
        return right > left ? { Left: left, Right: right, Bottom: bottom, Height: height } : null;
    });
    const { Left: windowLeft, Top: windowTop } = await app.Settled();
    const [left, right, bottom] = [box.Left * app.Scale, box.Right * app.Scale, box.Bottom * app.Scale];
    const middle = bottom - box.Height * app.Scale / 2;
    return ([[left + 2, middle], [(left + right) / 2, middle], [right - 3, middle], [left - 3, middle],
        [right + 3, middle], [(left + right) / 2, bottom + 3]] as const).map(([across, down]) =>
        [Math.round(windowLeft + across), Math.round(windowTop + down)] as const);
}

/** Requires that Windows finds its maximize button where the page draws it, and not beside it. */
async function RequireMaximizePlace(app: App): Promise<void> {
    const expected = "true,true,true,false,false,false";
    let problem = "";
    await LookFor("the maximize button of Windows in the place of that of the page", async () => {
        const points = await PointsAtMaximize(app);
        const found = await OnWindows(app).PartsAt(points);
        problem = `Windows finds, and not ${expected}: ${found.map(({ Part: part, Window: window }, place) =>
            `${String(part === _maximizeButton)} at ${String(points[place])} in ${window}`).join("; ")}.`;
        return found.map(({ Part: part }) => part === _maximizeButton).join() === expected;
    }, () => problem);
}

/** Rests the pointer on the maximize button until Windows shows its snap layouts below it. */
async function RequireSnapLayouts(app: App): Promise<void> {
    const [left, top] = await app.Spot(".window-button", "Maximize");
    Assert.notEqual(await OnWindows(app).KindAt([left, top + _snapLayouts.Distance]), _snapLayouts.Class,
        "the snap layouts before the pointer rested on the button");
    await app.Input({ Move: [left - 1, top] }, { Move: [left, top] });
    await LookFor("the snap layouts", async () =>
        await OnWindows(app).KindAt([left, top + _snapLayouts.Distance]) === _snapLayouts.Class);
    await app.Input({ Move: [left - 400, top + 400] });
    await LookFor("the end of the snap layouts", async () =>
        await OnWindows(app).KindAt([left, top + _snapLayouts.Distance]) !== _snapLayouts.Class);
}

/** The folders of the web views of the user. */
function WebViews(user: UserData): string {
    return Path.join(user.AppFolder, "WebView");
}

/** Removes the file or folder once no ended process holds it any more. */
async function RemoveOnceFree(path: string): Promise<void> {
    await LookFor(`the end of what holds ${path}`, () => {
        try {
            rmSync(path, { recursive: true, force: true });
            return true;
        } catch {
            return false;
        }
    });
}

/** The checks of what only Windows has. */
export const WindowsChecks: readonly ICheck[] = [
    {
        Name: "Windows shows its snap layouts at the maximize button, also after the user chose a larger text",
        Kind: "Window",

        /** Rests the pointer on the button. */
        async Run(stage) {
            const app = await stage.NewPage();
            await RequireMaximizePlace(app);
            await RunScript("TextSize.ps1", String(_largeText));

            try {
                await app.WaitForScale(_largeText);
                await RequireMaximizePlace(app);
                await app.ClickWindowButton("Maximize");
                await app.Window("the maximized window", state => state.IsMaximized);
                await app.WaitForScale(_largeText);
                await RequireMaximizePlace(app);
                await app.ClickWindowButton("Restore");
                await app.Window("the restored window", state => !state.IsMaximized);
                await app.WaitForScale(_largeText);
                await RequireSnapLayouts(app);
            } finally {
                await RunScript("TextSize.ps1", "1");
            }

            await app.WaitForScale(1);
        },
    },
    {
        Name: "On a display with a larger scale, the window fits the screen and a dropped file finds its box",
        Kind: "Window",
        LoggedErrors: [RefusedFiles],

        /** Starts the app at the scale. */
        async Run(stage) {
            // The runner sets the scale back after a check that failed.
            await OnWindows(await stage.NewPage()).SetDisplayScale(_largeDisplay.Step);
            const user = stage.NewUserWithFiles();
            const app = await stage.Start(user);
            await app.WaitForScale(_largeDisplay.Scale);
            const { Left: left, Top: top, Width: width, Height: height } = app.System.State;
            const [wide, high] = await app.Page(() =>
                [screen.availWidth * devicePixelRatio, screen.availHeight * devicePixelRatio] as const);
            Assert.ok(left >= 0 && top >= 0 && left + width <= wide + 1 && top + height <= high + 1,
                `the window ${[left, top, width, height].join()} on a screen of ${[wide, high].join()}`);
            await RequireMaximizePlace(app);
            await OpenSetup(app);
            await DropFile(stage, app, BoxOf("Mappings"), "Mappings");
            await WaitForFiles(app, user.GamePaths.Archive, stage.OtherFile());
            await OnWindows(app).SetDisplayScale(0);
        },
    },
    {
        Name: "The page follows a contrast theme of Windows",
        Kind: "Window",

        /** Turns the theme on and off. */
        async Run(stage) {
            const app = await stage.NewPage();

            try {
                await OnWindows(app).SetContrast(true);
                await app.Until("a page in the colors of the theme", () =>
                    matchMedia("(forced-colors: active)").matches);
            } finally {
                await OnWindows(app).SetContrast(false);
            }

            await app.Until("a page in its own colors", () => !matchMedia("(forced-colors: active)").matches);
        },
    },
    {
        Name: "The dialog opens at once although the server of the chosen file does not answer",
        Kind: "Input",

        /** Starts with the path of a file on such a server. */
        async Run(stage) {
            const user = stage.NewUser();
            user.KeepSettings("Setup.json", { ...user.GamePaths, Archive: _unansweredFile });
            const app = await stage.Start(user);
            await OpenSetup(app);
            await OpenDialog(app, "Pal-Windows.pak");
            await app.Keys("Escape");
            await WaitForNoDialog(app);
        },
    },
    {
        Name: "A shortcut that asks for a minimized window opens the app all the same",
        Kind: "Apart",

        /** Starts the app with that wish. */
        async Run(stage) {
            const running = await stage.Launch(stage.NewUserWithFiles(), {}, true);
            await running.Phase("UIShown");
            await new App(running).Window("the window", state => state.IsVisible && !state.IsMinimized
                && state.IsPageInPlace);
        },
    },
    {
        Name: "Each click of a fast series on the maximize button counts, and the edge above it resizes the window",
        Kind: "Window",

        /** Clicks the part of the button that stays under the pointer, three times and then once. */
        async Run(stage) {
            const app = await stage.NewPage();
            const { Left: left, Top: top, Width: width, Height: height } = app.System.State;
            const [middle] = await app.Spot(".window-button", "Maximize");
            const wide = await app.Page(() => screen.availWidth);
            // The maximized window has the button as far from the right side of the screen.
            const both = [Math.round((middle + wide - (left + width - middle)) / 2), top + _sharedDepth] as const;
            // The app puts the button that Windows knows over that of the page a moment after the page shows.
            await RequireMaximizePlace(app);
            await app.Input({ Move: both });
            await app.Settled();
            await app.Input(...[1, 2, 3].flatMap((): readonly InputStep[] => [{ Down: 1 }, { Up: 1 }]));
            await app.Window("the maximized window after three clicks", state => state.IsMaximized
                && state.IsPageInPlace);
            await RequireMaximizePlace(app);
            await app.Input({ Down: 1 }, { Up: 1 });
            await app.Window("the window after the fourth click", state => !state.IsMaximized && state.IsPageInPlace);
            await RequireMaximizePlace(app);
            const edge = [middle, top + 2] as const;
            await LookFor("the edge above the maximize button", async () =>
                (await OnWindows(app).PartsAt([edge]))[0]?.Part === _topEdge);
            const moves = new WindowMoves(app, stage);
            await moves.DragEdge("the edge above the maximize button", edge, [0, 10],
                [left, top + 10, width, height - 10]);
            await app.Input({ Up: 1 });
        },
    },
    {
        Name: "A start takes another folder for its web view while the browser of a killed app hangs",
        Kind: "Apart",

        /** Stops the browser and ends the app alone. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user);
            await running.Phase("UIShown");
            const browsers = (await running.Family()).filter(({ Name: name }) => name === "msedgewebview2.exe");
            Assert.notEqual(browsers.length, 0, "the browser");
            await Promise.all(browsers.map(({ Id: id }) => running.Hold(id, true)));
            running.Process.kill();
            await running.End();
            const next = await stage.Launch(user);
            await next.Phase("UIShown");
            Assert.deepEqual(readdirSync(WebViews(user)).toSorted(), ["1", "2"], "the folders of the web views");
        },
    },
    {
        Name: "A start removes the lock of a browser after a power cut, and passes over one that it cannot remove",
        Kind: "Apart",
        LoggedErrors: [_notRemoved],

        /** Leaves a file and a folder in the place of the lock. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const lock = Path.join(WebViews(user), "1", "EBWebView", "lockfile");
            mkdirSync(Path.dirname(lock), { recursive: true });
            writeFileSync(lock, "");
            const running = await stage.Launch(user);
            await running.Phase("UIShown");
            Assert.deepEqual(readdirSync(WebViews(user)), ["1"], "the folders after the power cut");
            running.Kill();
            await running.End();
            await RemoveOnceFree(WebViews(user));
            mkdirSync(lock, { recursive: true });
            const next = await stage.Launch(user);
            await next.Phase("UIShown");
            Assert.ok(existsSync(Path.join(WebViews(user), "2", "EBWebView")), "the second folder");
            Assert.ok(user.LoggedErrors.some(entry => entry.includes(_notRemoved) && entry.includes("lockfile")),
                user.ErrorLog);
        },
    },
    {
        Name: "Without WebView2, the app says what is missing and where to get it",
        Kind: "Apart",
        LoggedErrors: [_noWebView],

        /** Has the app look for WebView2 in an empty folder. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user, { WEBVIEW2_BROWSER_EXECUTABLE_FOLDER: user.GameFolder });
            await new App(running).Window("the message", state => state.Dialogs.length === 1, Limits.Load);
            const text = await running.MessageText();
            Assert.ok(text.includes("WebView2 Runtime"), text);
            Assert.ok(text.includes("https://developer.microsoft.com/en-us/microsoft-edge/webview2"), text);
            await running.ClickMessageButton("OK");
            await running.End();
            Assert.notEqual(running.Process.exitCode, 0, "the exit code");
        },
    },
    {
        Name: "The first start waits while another program holds the new .NET program",
        Kind: "Apart",

        /** Learns the folder of the program from one start, and holds the new file in the next one. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const folder = Path.join(user.AppFolder, "Program");
            const running = await stage.Launch(user);
            await running.Phase("AppAnswered");
            const [version = ""] = readdirSync(folder);
            running.Kill();
            await running.End();
            const program = Path.join(folder, version, _programFile);
            await RemoveOnceFree(program);
            const next = await stage.Launch(user);
            await OnWindows(new App(next)).HoldFile(`${program}.*`);
            await next.Phase("UIShown");
            Assert.equal(next.PhaseCount("AppAnswered"), 0, "a program that ran from a held file");
            await OnWindows(new App(next)).LetGoOfFile();
            await next.Phase("AppAnswered");
        },
    },
    {
        Name: "Another program can replace the archive while the app loads it",
        Kind: "Apart",

        /** Stops the .NET program during the loading, and replaces the archive as an update of the game does. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            user.PutGameFile("Archive", stage.MadeUpFile("archive_many_pals.pak"));
            const running = await stage.Launch(user);
            const app = await stage.Use(running);
            await PressInPage(app, ".strip-end button:last-child");
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            const programs = await ProcessesOf(running, DotNetProgram);
            await CloseToasts(app);
            await PressInPage(app, ".files-status button", "Test again");
            await WaitForStatus(app, _loading);
            await Promise.all(programs.map(id => running.Hold(id, true)));
            await app.Settled();
            await WaitForStatus(app, _loading);
            rmSync(user.GamePaths.Archive);
            user.PutGameFile("Archive", stage.MadeUpFile("archive_later_version.pak"));
            await Promise.all(programs.map(id => running.Hold(id, false)));
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            await CloseToasts(app);
            await PressInPage(app, ".files-status button", "Test again");
            await WaitForStatus(app, `${LoadedStatus}${LaterVersion}.`);
        },
    },
];