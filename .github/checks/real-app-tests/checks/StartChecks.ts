import Assert from "node:assert/strict";
import type { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { LookFor } from "../driver/Waits.ts";
import { LoadedStatus, OpenSetup, OpenTab, WaitForStatus } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** Closes the app with the button of its window, and gives the processes that it had. */
async function CloseWithButton(app: App, running: RunningApp): Promise<Readonly<{ Id: number; Name: string }>[]> {
    await running.Phase("AppAnswered");
    const processes = await running.Family();
    Assert.notEqual(processes.length, 0, "the processes of the app");
    await app.ClickWindowButton("Close");
    Assert.equal(await running.End(), 0, "the exit code");
    return [...processes];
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
            const processes = await CloseWithButton(await stage.Use(first), first);
            const second = await stage.Launch(user);
            const next = await stage.Use(second);
            await OpenTab(next);
            processes.push(...await CloseWithButton(next, second));
            await LookFor("the end of all processes", () => processes.every(({ Id: id }) => !second.IsRunning(id)),
                () => processes.filter(({ Id: id }) => second.IsRunning(id)).map(({ Name: name }) => name).join(", "),
                Limits.Load);
        },
    },
    {
        Name: "The page shows each category of its settings, and its content policy blocks a foreign picture alone",
        Kind: "Input",

        /** Opens all that shows a picture, a font or a text from a file. Only the real app has this policy. */
        async Run(stage) {
            const app = await stage.NewPage();
            await OpenSetup(app);
            await WaitForStatus(app, LoadedStatus);
            const count = await app.Page(() => probe.All(".category").length);

            for (const place of Array(count).keys()) {
                await app.ClickAt(await app.SpotAt(".category", place));
                await app.Until("the category", (wanted: number) =>
                    probe.All(".category")[wanted]?.getAttribute("aria-current") === "true", place);
            }

            await app.Click("details.licenses summary");
            await app.Until("the licenses", () => probe.All("textarea.licenses-text, .licenses-text").length > 0);
            Assert.deepEqual(await app.Page(() => probe.Blocked), [], "what the policy blocked of the app");
            await app.System.EvaluateInApp(
                "new Image().src = 'data:image/gif;base64,R0lGODlhAQABAAAAACw='; return '';");
            await app.Until("the blocked picture", () => probe.Blocked.join() === "img-src data");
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