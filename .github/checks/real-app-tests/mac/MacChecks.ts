import Assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import Path from "node:path";
import { DiskName } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import { DropAddress, RefusedFiles } from "../checks/DroppedFile.ts";
import { CountAnswers, WaitForAnswers } from "../checks/HostAnswers.ts";
import { MinimizedWindow, RequireAnswersWhileMinimized } from "../checks/MinimizedWindow.ts";
import { CloseToasts, GameVersion, LoadedStatus, MoveToFile, OpenDialog, OpenTab, WaitForFiles, WaitForStatus }
    from "../checks/PageSteps.ts";
import { Overshoot, PlaceOf, WindowMoves } from "../checks/WindowMoves.ts";
import type { App } from "../driver/App.ts";
import { EndProcess } from "../driver/EndProcess.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import { RepeatInput } from "../driver/RepeatInput.ts";
import type { Stage } from "../driver/Stage.ts";
import { LookFor } from "../driver/Waits.ts";
import { MacApp } from "./MacApp.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The name of the .NET program of the app. */
const _program = "PalworldRandomizer.AppProcess";

/** What the error log says when the process of the page ended. */
const _pageEnded = "The process of the page ended.";

/** What the message and the error log say about a page that does not answer. */
const _noAnswer = "Palworld Randomizer does not respond.";

/** The middle of the green button over a window in full screen. The window itself reports another place there. */
const _fullScreenButton = [62, 46] as const;

/** The names that the accessibility interface gives the green button. */
const _greenKinds: readonly string[] = ["AXFullScreenButton", "AXZoomButton"];

/** The distance between the middle of a button of the system and its right edge. */
const _buttonRadius = 6;

/** The most pixels between the middle of the buttons and that of the row of the tabs. */
const _heightError = 2;

/** How far a drag moves the window first, without what a fast drag adds. The second one brings it back. */
const _stripWay = 12;

/** The scale of the page after three presses of the key that enlarges it. */
const _largeScale = 1.5;

/** An archive whose name stands before those of both files of the game in the dialog. */
const _firstArchive = "Another.pak";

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

/** Moves the pointer to the top of the screen until the green button shows there, and clicks it. */
async function LeaveFullScreen(stage: Stage, app: App, system: MacApp): Promise<void> {
    /** Moves there, and tells whether the green button came. */
    async function ShowButton(): Promise<boolean> {
        await app.Input(..._heightsToTop.flatMap(top => [{ Move: [400, top] }, { Pause: 5 }] as const));
        return LookFor("the green button", async () => _greenKinds.includes(await system.KindAt(_fullScreenButton)),
            () => "", _titleBarLimit).catch((error: unknown) => {
            stage.CountRepeat(error);
            return false;
        });
    }

    await LookFor("the green button at the top of the screen", ShowButton);
    await app.ClickOutside(_fullScreenButton);
}

/** Requires that the first tab stands clear of the buttons of the system. */
async function RequireRoomForButtons(app: App, system: MacApp): Promise<void> {
    const { Left: left, ZoomButton: button } = system.State;
    const tab = left + await app.Page(() => probe.FirstTabLeft()) * app.Scale;
    Assert.ok(button !== null && button[0] + _buttonRadius < tab,
        `the first tab at ${String(tab)} lies on the buttons, whose last one is at ${String(button)}`);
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
 * Chooses the file by its path in the open dialog, which also brings the keys from the side bar to the files. Then
 * chooses with each arrow key the file of the path behind it. Enter closes the dialog only from the moment on that it
 * takes the key.
 */
async function ChooseFile(stage: Stage, app: App, path: string,
    ...moves: readonly (readonly [string, string])[]): Promise<void> {
    const system = MacAppOf(app);

    /** Counts an input that the new dialog lost. */
    function CountRepeat(problem: unknown): void {
        stage.CountRepeat(problem);
    }

    await RepeatInput(app, { What: "the box for a path", Limit: _pathBoxLimit, Send: () => system.OpenPathBox(),
        HasWorked: () => system.State.HasPathBox }, CountRepeat);
    await system.TypePath(path);
    await app.Window(`${path} in the dialog`, state => state.Dialogs[0]?.File === path && !system.State.HasPathBox);

    for (const [key, file] of moves) {
        await MoveToFile(app, key, file, () => system.State.Dialogs[0]?.File, CountRepeat);
    }

    await CloseDialog(app, system, "Enter", CountRepeat);
}

/** Closes the dialog with the key, and returns once the window takes clicks and has the keys. */
async function CloseDialog(app: App, system: MacApp, key: string, onRepeat: (problem: unknown) => void): Promise<void> {
    await RepeatInput(app, { What: "the closed dialog", Limit: _closeLimit, Send: () => app.Keys(key),
        HasWorked: () => system.State.Dialogs.length === 0 }, onRepeat);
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

        /** Enlarges the page, and clicks the green button twice, with a shortcut in between. */
        async Run(stage) {
            const app = await stage.NewPage();
            const system = MacAppOf(app);
            await RequireRoomForButtons(app, system);
            const { CloseButton: close, ZoomButton: zoom } = system.State;
            // A tab stands at the bottom of its row, and the buttons in the middle of it.
            const [, middle] = await app.Spot(".strip-entry");
            Assert.ok([close, zoom].every(button => button !== null && Math.abs(button[1] - middle) <= _heightError),
                `the buttons at ${String(close)} and ${String(zoom)}, and the row at the height ${String(middle)}`);
            await app.Shortcut("=", "=", "=");
            await app.WaitForScale(_largeScale);
            await RequireRoomForButtons(app, system);
            await app.Shortcut("0");
            await app.WaitForScale(1);
            const place = PlaceOf(await app.Settled()).join();
            const room = await app.Page(() => probe.FirstTabLeft());
            await app.ClickOutside(zoom ?? [0, 0]);
            await app.Window("full screen", () => system.State.IsFullScreen);
            await app.Until("the tabs in the room of the buttons", least => probe.FirstTabLeft() < least, room / 2);
            // The page gets the keys only with a click there (#857).
            await app.Click("[role=tab]");
            await OpenTab(app);
            await LeaveFullScreen(stage, app, system);
            await app.Window("the window as before", state => !system.State.IsFullScreen
                && PlaceOf(state).join() === place);
            await app.Until("the room beside the buttons again", least => probe.FirstTabLeft() === least, room);
        },
    },
    {
        Name: "The empty strip moves the window exactly, a click there leaves it, and a double click fills the screen",
        Kind: "Window",

        /** Clicks and drags the strip there and back, and clicks it twice in each size of the window. */
        async Run(stage) {
            const app = await stage.NewPage();
            const moves = new WindowMoves(app, stage);

            for (const distance of [_stripWay, -_stripWay - 2 * Overshoot]) {
                await moves.QuickPress(0, 0);
                await moves.FastDrag(distance);
            }

            const place = PlaceOf(await app.Settled());
            await moves.DoubleClickStrip();
            await app.Window("the maximized window", state => state.IsMaximized && state.Width > place[2]);
            await app.Until("the page in the maximized window", () => innerWidth === screen.availWidth);
            // The second click must not restore the window at once. The app also gets no press while macOS still brings
            // the window to its new size.
            await app.Until("both clicks on the page", () =>
                probe.Heard.filter(event => event.Type === "mouseup").length === 2);
            const { IsMaximized: isMaximized } = await app.Settled();
            Assert.ok(isMaximized, "the double click enlarged the window and restored it again");
            await moves.DoubleClickStrip();
            await moves.IsAt("a second double click", place);
            await OpenTab(app);
        },
    },
    {
        Name: MinimizedWindow,
        Kind: "Window",

        /** Minimizes the window with the yellow button, which lies in the middle between the red and the green one. */
        async Run(stage) {
            const app = await stage.NewPage();
            const system = MacAppOf(app);
            const { CloseButton: close, ZoomButton: zoom } = system.State;
            Assert.ok(close !== null && zoom !== null, "the window has no buttons");
            await RequireAnswersWhileMinimized(app,
                () => app.ClickOutside([Math.round((close[0] + zoom[0]) / 2), close[1]]), () => system.BringToFront());
        },
    },
    {
        Name: "A dropped address from another program changes neither the page nor its tabs",
        Kind: "Input",

        /** Drops an address, which a web view opens in the place of its page when nobody keeps it from that. */
        async Run(stage) {
            const app = await stage.NewPage();
            const pages = await app.Page(() => probe.Pages());
            await DropAddress(stage.Source, app, false, async () => {
                Assert.equal(await app.Page(() => probe.Pages()), pages, "the tabs after the drop");
                await OpenTab(app);
            });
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
                await app.ClickOutside(button);
            });
        },
    },
    {
        Name: "A new user chooses both files in the dialog of macOS, which shows others only after a switch on Setup",
        Kind: "Input",
        LoggedErrors: [RefusedFiles],

        /**
         * Chooses each file, and moves in the dialog for the archive over the mapping file to another archive and back.
         * macOS takes every file from the box for a path, so only the arrow keys show which files the dialog refuses.
         */
        async Run(stage) {
            const user = stage.NewUser();
            const { Archive: archive, Mappings: mappings } = user.GamePaths;
            const other = Path.join(user.GameFolder, _firstArchive);
            writeFileSync(other, "");
            const app = await stage.Start(user);
            await app.Until("the messages of a new user", () => probe.Toasts().length === 2);
            await CloseToasts(app);
            await OpenDialog(app, DiskName("Archive"));
            await ChooseFile(stage, app, archive, ["Up", other], ["Down", archive]);
            await WaitForFiles(app, archive, "");
            await OpenDialog(app, DiskName("Mappings"));
            await app.Window("the folder of the archive in the dialog", state =>
                state.Dialogs[0]?.Folder === user.GameFolder);
            await ChooseFile(stage, app, mappings);
            await WaitForFiles(app, archive, mappings);
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            await CloseToasts(app);
            await OpenDialog(app, DiskName("Archive"));
            await CloseDialog(app, MacAppOf(app), "Escape", problem => {
                stage.CountRepeat(problem);
            });
            await app.Click(".all-files-switch input");
            Assert.deepEqual(await app.Page(() => probe.FileBoxes()), [archive, mappings], "the files after Escape");
            await OpenDialog(app, DiskName("Archive"));
            await ChooseFile(stage, app, archive, ["Up", mappings]);
            await WaitForFiles(app, mappings, mappings);
        },
    },
    {
        Name: "A page that crashed comes back with a new .NET program in the place of the old one",
        Kind: "Apart",
        LoggedErrors: [_pageEnded],

        /**
         * Ends the process of the page. The app asks the new page every two seconds whether it still runs, and shows
         * its message after ten seconds without an answer.
         */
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
            await CountAnswers(app);
            await WaitForAnswers(app, Limits.Step);
            Assert.equal(user.LoggedErrors.length, 1, `the entries of ${user.ErrorLog}`);
        },
    },
    {
        Name: "An app whose page hangs shows a message, whose button Restart brings a working page",
        Kind: "Alone",
        LoggedErrors: [_noAnswer],

        /** Stops the process of the page. macOS shows the message over every window. */
        async Run(stage) {
            const system = MacAppOf(await stage.Start(stage.NewUserWithFiles()));
            await system.Phase("AppAnswered");
            const page = await system.PageProcess();
            await system.Hold(page, true);

            try {
                await system.PressInMessage(_noAnswer, "Restart");
                Assert.equal(await system.End(), 0, "the exit code of the app");
            } finally {
                // A process that stands still cannot end with its app.
                EndProcess(page);
            }

            await LookFor("the answer of .NET to the page of the new app", () =>
                system.PhaseCount("AppAnswered") === 2, () => system.Output, Limits.Load);
        },
    },
];