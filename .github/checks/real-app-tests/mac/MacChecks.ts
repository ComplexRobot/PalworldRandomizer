import Assert from "node:assert/strict";
import { RefusedFiles } from "../checks/DroppedFile.ts";
import { CloseToasts, GameVersion, LoadedStatus, OpenDialog, OpenTab, WaitForFiles, WaitForStatus }
    from "../checks/PageSteps.ts";
import { WindowMoves } from "../checks/WindowMoves.ts";
import type { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import { RepeatInput } from "../driver/RepeatInput.ts";
import type { Stage } from "../driver/Stage.ts";
import { GameFileNames } from "../driver/UserData.ts";
import { LookFor } from "../driver/Waits.ts";
import { MacApp } from "./MacApp.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The name of the .NET program of the app. */
const _program = "PalworldRandomizer.AppProcess";

/** What the error log says when the process of the page ended. */
const _pageEnded = "The process of the page ended.";

/** The middle of the green button over a window in full screen. The window itself reports another place there. */
const _fullScreenButton = [62, 46] as const;

/** The names that the accessibility interface gives the green button. */
const _greenKinds: readonly string[] = ["AXFullScreenButton", "AXZoomButton"];

/** The distance between the middle of a button of the system and its right edge. */
const _buttonRadius = 6;

/** The heights of the moves to the top of the screen that bring the title bar back in full screen. */
const _heightsToTop = [80, 60, 40, 20, 10, 5, 0] as const;

/** The milliseconds after which the key that closes a dialog counts as lost. */
const _closeLimit = 400;

/** The milliseconds after which the keys for the box for a path count as lost. */
const _pathBoxLimit = 1500;

/** The most milliseconds until the title bar shows after these moves. */
const _titleBarLimit = 1000;

/** The app as macOS runs it. */
function MacAppOf(app: App): MacApp {
    if (!(app.System instanceof MacApp)) {
        throw new Error("The check runs only on macOS.");
    }

    return app.System;
}

/** The left edge of the first tab on the page. */
function FirstTabLeft(app: App): Promise<number> {
    return app.Page(() => Math.min(...probe.All(".strip-entry").map(entry => entry.getBoundingClientRect().left)));
}

/** Moves the pointer to the top of the screen until the green button shows there, and clicks it. */
async function LeaveFullScreen(app: App, system: MacApp): Promise<void> {
    await LookFor("the green button at the top of the screen", async () => {
        await app.Input(..._heightsToTop.flatMap(top => [{ Move: [400, top] }, { Pause: 5 }] as const));
        return LookFor("the green button", async () => _greenKinds.includes(await system.KindAt(_fullScreenButton)),
            () => "", _titleBarLimit).catch(() => false);
    });
    await app.Input({ Move: _fullScreenButton }, { Down: 1 }, { Up: 1 });
}

/** Has the app end by the act, and fails unless its .NET and its page end with it. */
async function RequireEnd(stage: Stage, act: (app: App, system: MacApp) => Promise<void>): Promise<void> {
    const app = await stage.NewPage();
    const system = MacAppOf(app);
    const page = await system.PageProcess();
    const programs = await LookFor("the .NET program", async () => {
        const family = await system.Family();
        return family.length > 0 && family;
    }, () => system.Output, Limits.Load);
    await act(app, system);
    Assert.equal(await system.End(), 0, "the exit code of the app");
    await LookFor("the end of each process", () => ![page, ...programs.map(program => program.Id)]
        .some(id => system.IsRunning(id)), () => JSON.stringify(programs));
}

/**
 * Chooses the file by its path in the open dialog, or the one beside it that the arrow key then reaches. Enter closes
 * the dialog only from the moment on that it takes the key.
 */
async function ChooseFile(stage: Stage, app: App, path: string, ...arrows: readonly string[]): Promise<void> {
    const system = MacAppOf(app);

    /** Counts an input that the new dialog lost. */
    function CountRepeat(problem: unknown): void {
        stage.CountRepeat(problem);
    }

    await RepeatInput(app, { What: "the box for a path", Limit: _pathBoxLimit, Send: () => system.OpenPathBox(),
        HasWorked: () => system.State.HasPathBox }, CountRepeat);
    await system.Select(path);
    await app.Keys(...arrows);
    await RepeatInput(app, { What: "the closed dialog", Limit: _closeLimit, Send: () => app.Keys("Enter"),
        HasWorked: () => system.State.Dialogs.length === 0 }, CountRepeat);
    // The closed dialog fades over the window and takes the clicks until then.
    await app.Window("the window on top with the keys", state => state.IsActive && system.State.IsOnTop);
}

/** The numbers of the .NET programs of the app. */
async function ProgramsOf(app: MacApp): Promise<readonly number[]> {
    const family = await app.Family();
    return family.filter(({ Name: name }) => name.includes(_program)).map(({ Id: id }) => id);
}

/** The checks of what only macOS has. */
export const MacChecks: readonly ICheck[] = [
    {
        Name: "The green button opens and leaves full screen, and the tabs keep clear of the buttons in the window",
        Kind: "Window",

        /** Clicks the green button twice. */
        async Run(stage) {
            const app = await stage.NewPage();
            const system = MacAppOf(app);
            const { Left: left, Top: top, Width: width, Height: height, ZoomButton: button } = system.State;
            const room = await FirstTabLeft(app);
            Assert.ok(button !== null && button[0] + _buttonRadius < left + room, "the first tab lies on the buttons");
            await app.Input({ Move: button }, { Down: 1 }, { Up: 1 });
            await app.Window("full screen", () => system.State.IsFullScreen);
            await app.Until("the tabs in the room of the buttons", least => Math.min(...probe.All(".strip-entry")
                .map(entry => entry.getBoundingClientRect().left)) < least, room / 2);
            await LeaveFullScreen(app, system);
            await app.Window("the window as before", state => !system.State.IsFullScreen && state.Left === left
                && state.Top === top && state.Width === width && state.Height === height);
            await app.Until("the room beside the buttons again", least => Math.min(...probe.All(".strip-entry")
                .map(entry => entry.getBoundingClientRect().left)) === least, room);
        },
    },
    {
        Name: "The empty strip moves the window exactly, and a click there leaves it",
        Kind: "Window",

        /** Clicks and drags the strip there and back. */
        async Run(stage) {
            const app = await stage.NewPage();
            const moves = new WindowMoves(app, stage);

            // The ways end clear of the sides of the small screen, to which macOS pulls a window near them.
            for (const distance of [12, 12]) {
                await moves.QuickPress(0, 0);
                await moves.FastDrag(distance);
            }

            await OpenTab(app);
        },
    },
    {
        Name: "Command+Q ends the app with its .NET program and its page",
        Kind: "Window",

        /** Presses the keys. */
        async Run(stage) {
            await RequireEnd(stage, app => app.Shortcut("q"));
        },
    },
    {
        Name: "The red button ends the app with its .NET program and its page",
        Kind: "Window",

        /** Clicks the button. */
        async Run(stage) {
            await RequireEnd(stage, async (app, system) => {
                const { CloseButton: button } = system.State;
                Assert.ok(button !== null, "the window has no red button");
                await app.Input({ Move: button }, { Down: 1 }, { Up: 1 });
            });
        },
    },
    {
        Name: "A new user chooses both files in the dialog of macOS, which shows others only after a switch on Setup",
        Kind: "Input",
        LoggedErrors: [RefusedFiles],

        /**
         * Chooses each file, and tries to reach the mapping file in the dialog for the archive. macOS takes every file
         * from the box for a path, so only the arrow key shows which files the dialog refuses.
         */
        async Run(stage) {
            const user = stage.NewUser();
            const { Archive: archive, Mappings: mappings } = user.GamePaths;
            const app = await stage.Start(user);
            await app.Until("the messages of a new user", () => probe.Toasts().length === 2);
            await CloseToasts(app);
            await OpenDialog(app, GameFileNames.Archive);
            await ChooseFile(stage, app, archive, "Up");
            await WaitForFiles(app, archive, "");
            await OpenDialog(app, GameFileNames.Mappings);
            await app.Window("the folder of the archive in the dialog", state =>
                state.Dialogs[0]?.Folder === user.GameFolder);
            await ChooseFile(stage, app, mappings);
            await WaitForFiles(app, archive, mappings);
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            await CloseToasts(app);
            await app.Click(".all-files-switch input");
            await OpenDialog(app, GameFileNames.Archive);
            await ChooseFile(stage, app, archive, "Up");
            await WaitForFiles(app, mappings, mappings);
        },
    },
    {
        Name: "A page that crashed comes back with a new .NET program in the place of the old one",
        Kind: "Apart",
        LoggedErrors: [_pageEnded],

        /** Ends the process of the page. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const app = await stage.Start(user);
            const system = MacAppOf(app);
            await system.WatchRequests();
            await system.Phase("AppAnswered");
            const before = await ProgramsOf(system);
            Assert.equal(before.length, 1, "the .NET programs before");
            const page = await system.PageProcess();
            await system.EndRequests();
            process.kill(page, "SIGKILL");
            await system.Phase("AppAnswered", 2);
            await app.Until("the tab of the new page", () => probe.All("[role=tab]").length === 1);
            await LookFor("one new .NET program", async () => {
                const after = await ProgramsOf(system);
                return after.length === 1 && after[0] !== before[0];
            });
            Assert.equal(user.LoggedErrors.length, 1, `the entries of ${user.ErrorLog}`);
        },
    },
];