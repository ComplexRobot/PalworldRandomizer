import Assert from "node:assert/strict";
import type { ICheck } from "../driver/ICheck.ts";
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
            await running.Ended;
            Assert.equal(running.Process.exitCode, 0, "the exit code");
            const next = await stage.Start(user);
            await LookFor("the end of all processes", () => family.every(({ Id: id }) => !running.IsRunning(id)),
                () => family.filter(({ Id: id }) => running.IsRunning(id)).map(({ Name: name }) => name).join(", "));
            await OpenTab(next);
        },
    },
    {
        Name: "The app opens one titled window in front, whose page fills it and has the keys",
        Kind: "Window",

        /** Compares the window with its page. */
        async Run(stage) {
            const app = await stage.Start(stage.NewUserWithFiles());
            const { Title: title, Width: width, Height: height, ...state } = app.System.State;
            Assert.deepEqual([title, state.IsMaximized, state.IsMinimized, state.Dialogs],
                ["Palworld Randomizer", false, false, []], "the window");
            Assert.deepEqual(await app.Page(() => [innerWidth, innerHeight]), [width, height], "the size of the page");
        },
    },
];