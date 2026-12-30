import Assert from "node:assert/strict";
import { rmSync } from "node:fs";
import type { App } from "../driver/App.ts";
import { ControlsOf } from "../driver/ControlsOf.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { MadeUpFiles } from "../driver/MadeUpFiles.ts";
import { GameFileNames } from "../driver/UserData.ts";
import { LookFor } from "../driver/Waits.ts";
import { DotNetProgram, ProcessesOf } from "./AppProcesses.ts";
import { BoxOf, DropFile, RefusedFiles } from "./DroppedFile.ts";
import { ChooseFile, CloseToasts, GameVersion, LaterVersion, LoadedStatus, OpenDialog, OpenSetup, OpenTab, PressInPage,
    WaitForFiles, WaitForNoDialog, WaitForStatus, WaitForText, WaitForToast } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The scale of the page after three presses of the key that shrinks it. */
const _smallScale = 0.75;

/** The name that the dialog gives the files of the archive's type. */
const _archiveType = "Archives";

/** What the error log says about a valid archive with a damaged mapping file, and with one that is out of date. */
const _refusal = "The archive is Passed and the mapping file is Unreadable.";
const _oldMappings = "The archive is Passed and the mapping file is OutOfDate.";

/** What Setup says while the app loads the files. */
const _loading = "Loading the game data.";

/** The table that is missing in an archive, as the error log names it. */
const _missingTable = "DT_CapturedCagePal";

/** Presses the button that tests the files again. */
async function TestAgain(app: App): Promise<void> {
    await CloseToasts(app);
    await PressInPage(app, ".files-status button", "Test again");
}

/** The checks of the files of the game and of what else the user takes from the system into the app. */
export const FileChecks: readonly ICheck[] = [
    {
        Name: "A new user chooses both files in the dialogs of the system, which open where the user last was",
        Kind: "Input",
        LoggedErrors: [RefusedFiles],

        /** Chooses each file and one of another type, and cancels a dialog. */
        async Run(stage) {
            const user = stage.NewUser();
            const { Archive: archive, Mappings: mappings } = user.GamePaths;
            const app = await stage.Start(user);
            await app.Until("the messages of a new user", () => probe.Toasts().length === 2);
            await CloseToasts(app);
            await OpenDialog(app, GameFileNames.Archive);
            await ChooseFile(app, archive);
            await WaitForFiles(app, archive, "");
            await OpenDialog(app, GameFileNames.Mappings);
            // The host answers the page during the dialog, or it would offer a restart after a while.
            await app.System.EvaluateInApp(
                "return String(await __TAURI_INTERNALS__.invoke('plugin:window|is_maximized', { label: 'main' }))");
            await app.Window("the folder of the archive in the dialog", state =>
                state.Dialogs[0]?.Folder === user.GameFolder);
            await ChooseFile(app, mappings);
            await WaitForFiles(app, archive, mappings);
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            await LookFor("the version in the settings", () => user.Settings("Setup.json").GameVersion === GameVersion);
            await CloseToasts(app);
            const { Types: types } = await OpenDialog(app, GameFileNames.Archive);
            Assert.equal(types[0], _archiveType, "the first type of files in the dialog");
            Assert.equal(types.length, 2, `the types ${types.join(", ")}`);
            await ControlsOf(app.System).ChooseType(types[1] ?? "");
            await app.Window("the other type", state => state.Dialogs[0]?.Types[0] === types[1]);
            await ChooseFile(app, stage.OtherFile());
            await WaitForStatus(app, "is damaged or not the game's archive.");
            await OpenDialog(app, GameFileNames.Mappings);
            await app.Keys("Escape");
            await WaitForNoDialog(app);
            await WaitForFiles(app, stage.OtherFile(), mappings);
        },
    },
    {
        Name: "The app follows each change of the game files, says what is wrong and writes it into the error log",
        Kind: "Apart",
        LoggedErrors: [_refusal, _oldMappings, _missingTable],

        /** Replaces the files as an update of the game does. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const app = await stage.Start(user);
            await PressInPage(app, ".strip-end button:last-child");
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            user.PutGameFile("Archive", stage.MadeUpFile("archive_later_version.pak"));
            await TestAgain(app);
            await WaitForToast(app, `The game now has the version ${LaterVersion}.`);
            await WaitForStatus(app, `${LoadedStatus}${LaterVersion}.`);
            user.PutGameFile("Mappings", stage.MadeUpFile("mappings_damaged.usmap"));
            await TestAgain(app);
            await WaitForStatus(app, `${GameFileNames.Mappings} is damaged or no mapping file.`);
            await WaitForToast(app, "The game files did not pass the test");
            await LookFor("the refusal in the error log", () =>
                user.ErrorLog.includes(_refusal));
            user.PutGameFile("Mappings", stage.MadeUpFile("mappings_old.usmap"));
            await TestAgain(app);
            await WaitForToast(app, `${GameFileNames.Mappings} looks out of date`);
            user.PutGameFile("Mappings", stage.MadeUpFile(MadeUpFiles.Mappings));
            user.PutGameFile("Archive", stage.MadeUpFile("archive_without_cages.pak"));
            await TestAgain(app);
            await WaitForToast(app, "The game data could not be loaded");
            user.PutGameFile("Archive", stage.MadeUpFile("archive_later_version.pak"));
            await TestAgain(app);
            await WaitForStatus(app, `${LoadedStatus}${LaterVersion}.`);
        },
    },
    {
        Name: "Another program can replace the archive while the app loads it",
        Kind: "Apart",

        /** Stops the .NET program during the loading, and replaces the archive as an update of the game does. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            user.PutGameFile("Archive", stage.MadeUpFile("archive_many_pals.pak"));
            const running = await stage.Launch(user);
            const app = await stage.Use(running);
            await PressInPage(app, ".strip-end button:last-child");
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            const programs = await ProcessesOf(running, DotNetProgram);
            await TestAgain(app);
            await WaitForStatus(app, _loading);
            await Promise.all(programs.map(id => running.Hold(id, true)));
            await app.Settled();
            await WaitForStatus(app, _loading);
            rmSync(user.GamePaths.Archive);
            user.PutGameFile("Archive", stage.MadeUpFile("archive_later_version.pak"));
            await Promise.all(programs.map(id => running.Hold(id, false)));
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            await TestAgain(app);
            await WaitForStatus(app, `${LoadedStatus}${LaterVersion}.`);
        },
    },
    {
        Name: "A start without one of the files opens Setup and finds the file again at the next start",
        Kind: "Apart",

        /** Takes the mapping file away, as a drive that is not plugged in. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const { Archive: archive, Mappings: mappings } = user.GamePaths;
            rmSync(mappings);
            const running = await stage.Launch(user);
            const app = await stage.Use(running);
            await WaitForFiles(app, archive, mappings);
            await WaitForToast(app, `${GameFileNames.Mappings} is not at its place anymore`);
            running.Kill();
            await running.End();
            Assert.deepEqual(user.Settings("Setup.json"), user.GamePaths, "the settings after that start");
            user.PutGameFile("Mappings", stage.MadeUpFile(MadeUpFiles.Mappings));
            const next = await stage.Start(user);
            await next.Until("the New Tab page", () => probe.All("[role=tabpanel] .search-box").length === 1);
        },
    },
    {
        Name: "A file from another program goes into the box under the pointer at each size of the page, or nowhere",
        Kind: "Input",
        IsForMac: true,
        LoggedErrors: [RefusedFiles],

        /** Drops a file beside the boxes and on each of them. */
        async Run(stage) {
            const app = await stage.NewPage();
            await OpenSetup(app);
            const before = await app.Page(() => probe.FileBoxes());
            const file = stage.OtherFile();
            await DropFile(stage, app, "[role=tab]", null);
            await DropFile(stage, app, BoxOf("Mappings"), "Mappings");
            // The first drop would have shown by now, because the page takes the drops in their order.
            await WaitForFiles(app, before[0] ?? "", file);
            await app.Shortcut("-", "-", "-");
            await app.WaitForScale(_smallScale);
            await DropFile(stage, app, BoxOf("Archive"), "Archive");
            await WaitForFiles(app, file, file);
            await WaitForStatus(app, "is damaged or not the game's archive.");
        },
    },
    {
        Name: "The keys with which a browser reloads, prints and searches a page do nothing",
        Kind: "Input",
        IsForMac: true,

        /** Presses the keys and goes on typing. */
        async Run(stage) {
            const app = await stage.NewPage();
            await app.Type("one");
            await WaitForText(app, "one");
            await app.Keys("F5");
            await app.Shortcut("r", "p", "f");
            await OpenTab(app);
            await app.Type("two");
            await WaitForText(app, "two");
            Assert.equal(await app.Page(() => probe.All("[role=tab]").length), 2, "the tabs");
            // The dialog for printing takes the keys from the window. macOS does not list it among those for files.
            await app.Window("the window with the keys and without a dialog", state => state.IsActive
                && state.Dialogs.length === 0);
        },
    },
    {
        Name: "Cut, copied and pasted text goes through the clipboard of the system",
        Kind: "Input",
        IsForMac: true,

        /** Uses the clipboard with the keys. */
        async Run(stage) {
            const app = await stage.NewPage();
            await app.Type("one");
            await WaitForText(app, "one");
            await app.Shortcut("a", "x");
            await WaitForText(app, "");
            await OpenTab(app);
            await app.Shortcut("v");
            await WaitForText(app, "one");
            await app.Type("x");
            await WaitForText(app, "onex");
            await app.Shortcut("a", "c", "v", "v");
            await WaitForText(app, "onexonex");
        },
    },
];