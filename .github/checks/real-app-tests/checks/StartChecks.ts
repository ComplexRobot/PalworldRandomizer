// Only the real app has a window of the system, processes that can stay behind and the keys at its start. A test of the
// logic has none of them.
import Assert from "node:assert/strict";
import type { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IProcess } from "../driver/IProcess.ts";
import { Limits } from "../driver/Limits.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { LookFor } from "../driver/Waits.ts";
import { LeastSize } from "../driver/WindowSizes.ts";
import { OpenTab } from "./PageSteps.ts";

/** Closes the app with the button of its window, and gives the processes that it had. */
async function CloseWithButton(app: App, running: RunningApp): Promise<readonly IProcess[]> {
    await running.Phase("AppAnswered");
    const processes = await running.Family();
    Assert.notEqual(processes.length, 0, "the processes of the app");
    await app.ClickWindowButton("Close");
    Assert.equal(await running.End(), 0, "the exit code");
    return processes;
}

/** The checks of the start of the app and of its end. */
export const StartChecks: readonly ICheck[] = [
    {
        Name: "The close button ends the app with all its processes, and the app opens again right after that",
        Kind: "Input",

        /**
         * Closes the window with its button, and that of a second app too. While the second one runs, it can use the
         * web view of the first, and Windows can give it the number of an ended process.
         */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const first = await stage.Launch(user);
            const before = await CloseWithButton(await stage.Use(first), first);
            const second = await stage.Launch(user);
            const next = await stage.Use(second);
            await OpenTab(next);
            const processes = [...before, ...await CloseWithButton(next, second)];
            await LookFor("the end of all processes", () => processes.every(({ Id: id }) => !second.IsRunning(id)),
                () => processes.filter(({ Id: id }) => second.IsRunning(id)).map(({ Name: name }) => name).join(", "),
                Limits.Load);
        },
    },
    {
        Name: "The app opens one titled window in front and in the middle of the screen, and its page has the keys",
        Kind: "Window",
        IsForMac: true,

        /** Compares the window with its page and with the screen. */
        async Run(stage) {
            const app = await stage.Use(await stage.Launch(stage.NewUserWithFiles(), {}, { MustOpenInFront: true }));
            const { Title: title, Left: left, Top: top, Width: width, Height: height, ...state } = app.System.State;
            Assert.deepEqual([title, state.IsMaximized, state.IsMinimized, state.Dialogs],
                ["Palworld Randomizer", false, false, []], "the window");
            const [wide, high, above, ...page] = await app.Page(() => [screen.availWidth, screen.availHeight,
                Number(Reflect.get(screen, "availTop") ?? 0), innerWidth, innerHeight] as const);
            Assert.deepEqual(page, [width, height], "the size of the page");
            Assert.ok(Math.abs(2 * left + width - wide) <= 2 && Math.abs(2 * (top - above) + height - high) <= 2,
                `the window ${[left, top, width, height].join()} on a screen of ${String(wide)}x${String(high)}`);
            // Only X tells another program the least size of a window.
            Assert.deepEqual(state.LeastSize, process.platform === "linux" ? LeastSize : undefined);
        },
    },
];