import { execFileSync } from "node:child_process";
import { closeSync, constants, openSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import Path from "node:path";
import type { ICheck } from "../driver/ICheck.ts";
import { LookFor } from "../driver/Waits.ts";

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
    } catch {
        return null;
    }
}

/** The checks of what only Linux has. */
export const LinuxChecks: readonly ICheck[] = [
    {
        Name: "A page that shows late also shows on a display with a scale of 2",
        Kind: "Apart",

        /** Holds the settings back, which the page needs to show anything, until WebKitGTK draws it no more. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const settings = Path.join(user.AppFolder, "Config", "Setup.json");
            const text = readFileSync(settings, "utf8");
            rmSync(settings);
            execFileSync("mkfifo", [settings]);
            const running = await stage.Launch(user, { GDK_SCALE: "2" });
            const end = await LookFor("a page that reads its settings", () => WritingEnd(settings));

            try {
                await running.Evaluate(_restOfFrames);
                writeFileSync(end, text);
            } finally {
                closeSync(end);
            }

            await running.Phase("UIShown");
        },
    },
];