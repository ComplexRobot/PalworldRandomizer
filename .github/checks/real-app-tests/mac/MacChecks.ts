import Assert from "node:assert/strict";
import type { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import type { Stage } from "../driver/Stage.ts";
import { LookFor } from "../driver/Waits.ts";
import { MacApp } from "./MacApp.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The middle of the green button over a window in full screen. The window itself reports another place there. */
const _fullScreenButton = [62, 46] as const;

/** The names that the accessibility interface gives the green button. */
const _greenKinds: readonly string[] = ["AXFullScreenButton", "AXZoomButton"];

/** The distance between the middle of a button of the system and its right edge. */
const _buttonRadius = 6;

/** The moves that bring the title bar back in full screen: from the middle of the screen to its top. */
const _movesToTop = [80, 60, 40, 20, 10, 5, 0].flatMap(top => [{ Move: [400, top] }, { Pause: 5 }] as const);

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
        await app.Input(..._movesToTop);
        return LookFor("the green button", async () => _greenKinds.includes(await system.KindAt(_fullScreenButton)),
            () => "", _titleBarLimit).catch(() => false);
    });
    await app.Input({ Move: _fullScreenButton }, { Down: 1 }, { Up: 1 });
}

/** Has the app end by the act, and fails unless its .NET and its page end with it. */
async function RequireEnd(stage: Stage, act: (app: App, system: MacApp) => Promise<void>): Promise<void> {
    const app = await stage.Start(stage.NewUserWithFiles());
    const system = MacAppOf(app);
    const page = await system.PageProcess();
    const programs = await LookFor("the .NET program", async () => {
        const family = await system.Family();
        return family.length > 0 && family;
    }, () => system.Output, Limits.Load);
    await act(app, system);
    Assert.equal(await system.Ended, 0, "the exit code of the app");
    await LookFor("the end of each process", () => ![page, ...programs.map(program => program.Id)]
        .some(id => system.IsRunning(id)), () => JSON.stringify(programs));
}

/** The checks of what only macOS has. */
export const MacChecks: readonly ICheck[] = [
    {
        Name: "The green button opens and leaves full screen, and only the window has room for the buttons beside the tabs",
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
];