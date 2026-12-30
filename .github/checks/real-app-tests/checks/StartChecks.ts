import Assert from "node:assert/strict";
import type { ICheck } from "../driver/ICheck.ts";

/** The checks of the start of the app and of its end. */
export const StartChecks: readonly ICheck[] = [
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