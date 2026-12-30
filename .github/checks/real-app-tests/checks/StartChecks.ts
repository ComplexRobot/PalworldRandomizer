import Assert from "node:assert/strict";
import type { ICheck } from "../driver/ICheck.ts";
import { Limits } from "../driver/Limits.ts";
import { LookFor } from "../driver/Waits.ts";
import { OpenTab } from "./PageSteps.ts";

/** The checks of the start of the app and of its end. */
export const StartChecks: readonly ICheck[] = [
    {
        Name: "The close button ends the app with all its processes, and the app opens again right after that",
        Kind: "Input",

        /** Closes the window with its button. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user);
            const app = await stage.Use(running);
            await running.Phase("AppAnswered");
            const family = await running.Family();
            Assert.notEqual(family.length, 0, "the processes of the app");
            await app.ClickWindowButton("Close");
            Assert.equal(await running.End(), 0, "the exit code");
            const next = await stage.Start(user);
            await LookFor("the end of all processes", () => family.every(({ Id: id }) => !running.IsRunning(id)),
                () => family.filter(({ Id: id }) => running.IsRunning(id)).map(({ Name: name }) => name).join(", "),
                Limits.Load);
            await OpenTab(next);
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
            Assert.deepEqual(state.LeastSize, process.platform === "linux" ? [480, 360] : undefined);
        },
    },
];