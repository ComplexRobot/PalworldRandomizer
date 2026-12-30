// Only Windows refuses to remove a file that a program reads. The tests of the logic that load an archive from the disk
// run on Linux, so they cannot show that the .NET program permits the removal.
import { rmSync } from "node:fs";
import type { ICheck } from "../driver/ICheck.ts";
import { MadeUpFiles } from "../driver/MadeUpFiles.ts";
import { DotNetProgram, ProcessesOf } from "./AppProcesses.ts";
import { GameVersion, LaterVersion, LoadedStatus, PressSetupButton, TestAgain, WaitForStatus } from "./PageSteps.ts";

/** What Setup says while the app loads the files. */
const _loading = "Loading the game data.";

/** The check of an open archive. Only Windows can refuse to remove a file that a program reads. */
export const ArchiveChecks: readonly ICheck[] = [
    {
        Name: "Another program can replace the archive while the app loads it",
        Kind: "Apart",

        /** Stops the .NET program during the loading, and replaces the archive as an update of the game does. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            user.PutGameFile("Archive", stage.MadeUpFile("archive_many_pals.pak"));
            const running = await stage.Launch(user);
            const app = await stage.Use(running);
            await PressSetupButton(app);
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            const programs = await ProcessesOf(running, DotNetProgram);
            await TestAgain(app);
            await WaitForStatus(app, _loading);
            await Promise.all(programs.map(id => running.Hold(id, true)));
            await app.Settled();
            await WaitForStatus(app, _loading);
            rmSync(user.GamePaths.Archive);
            user.PutGameFile("Archive", stage.MadeUpFile(MadeUpFiles.LaterArchive));
            await Promise.all(programs.map(id => running.Hold(id, false)));
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            await TestAgain(app);
            await WaitForStatus(app, `${LoadedStatus}${LaterVersion}.`);
        },
    },
];