// Each check ends, stops or blocks a real process or folder. The tests of the logic start the .NET program, but none of
// them has the host or the web view, so they cannot show that the host notices a page that hangs, brings a new app up
// and leaves nothing behind.
import Assert from "node:assert/strict";
import { mkdirSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { DotNetVersion } from "../../../../PalworldRandomizer.DomRenderer/Tauri/DotNetVersion.ts";
import { App } from "../driver/App.ts";
import { ControlsOf } from "../driver/ControlsOf.ts";
import { HasCode, HeldCodes } from "../driver/HasCode.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IDialog } from "../driver/IDialog.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { LookFor } from "../driver/Waits.ts";
import { DotNetProgram, ProcessesOf } from "./AppProcesses.ts";
import { GameVersion, LoadedStatus, PressSetupButton, WaitForStatus, WaitForToast } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** What the message says about a page that does not answer. */
const _noAnswer = "Palworld Randomizer does not respond.";

/** What it says when the app cannot start, and why. */
const _notStarted = "Palworld Randomizer could not start. The app cannot write to";

/** The processes that run a page, by the ends of their names. */
const _pageProcess = /WebKitWebProcess|renderer$/u;

/** What the error log says when the .NET program ended by itself. */
const _programEnded = process.platform === "win32" ? "The .NET program of the app ended with the exit code"
    : "The .NET program of the app was ended by the signal";

/** What it says when nothing takes the output of the app. */
const _noReader = "The standard output of the app takes no more lines";

/** What it says when the app cannot read the folder with its .NET, and about each other error of the system. */
const _noFolder = "failed to read directory";
const _systemError = "os error";

/** The most milliseconds until the message about a start that hangs. The app waits a minute for its page. */
const _startLimit = 75_000;

/** The one message that the app shows outside of its page. */
async function Message(app: RunningApp, limit: number = Limits.Load): Promise<IDialog> {
    const state = await new App(app).Window("a message of the app", ({ Dialogs: dialogs }) =>
        dialogs.length === 1 && dialogs[0]?.Buttons.length !== 0, limit);
    const [message] = state.Dialogs;

    if (message === undefined) {
        throw new Error("The message closed again.");
    }

    return message;
}

/** Counts how often the text holds the part. */
function CountOf(text: string, part: string): number {
    return text.split(part).length - 1;
}

/** Clicks Restart, and waits until the app ended and another one shows its page. */
async function Restart(app: RunningApp): Promise<void> {
    const count = app.PhaseCount("UIShown");
    await ControlsOf(app).ClickMessageButton("Restart");
    Assert.equal(await app.End(), 0, "the exit code of the app");
    await LookFor("the page of the new app", () => app.PhaseCount("UIShown") === count + 1, () => app.Output,
        Limits.Load);
}

/** The checks of what the app does about faults of its page, of its program and around it. */
export const RecoveryChecks: readonly ICheck[] = [
    {
        Name: "An app whose page crashed offers a restart, which brings a working page",
        Kind: "Apart",
        LoggedErrors: [_noAnswer],

        /** Ends the process of the page. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user);
            await stage.Use(running);
            (await ProcessesOf(running, _pageProcess)).forEach(id => process.kill(id, "SIGKILL"));
            const { Buttons: buttons } = await Message(running);
            const text = await running.MessageText();
            Assert.ok(text.includes(_noAnswer), text);
            Assert.deepEqual(buttons.toSorted(), ["Restart", "Wait"]);
            Assert.equal(CountOf(user.ErrorLog, _noAnswer), 1, "entries of the error log");
            await Restart(running);
        },
    },
    {
        Name: "An app whose page hangs goes on when the user waits, and restarts when it hangs again",
        Kind: "Apart",
        LoggedErrors: [_noAnswer],

        /** Stops the process of the page twice, and lets it go on after the first time. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user);
            const app = await stage.Use(running);
            const pages = await ProcessesOf(running, _pageProcess);
            await Promise.all(pages.map(id => running.Hold(id, true)));
            await Message(running);
            await Promise.all(pages.map(id => running.Hold(id, false)));
            await ControlsOf(running).ClickMessageButton("Wait");
            await app.Window("no message", state => state.Dialogs.length === 0);
            await app.Until("the page", () => probe.All("[role=tab]").length === 1);
            Assert.equal(CountOf(user.ErrorLog, _noAnswer), 1, "entries of the error log");
            await Promise.all(pages.map(id => running.Hold(id, true)));
            await Message(running);
            await Restart(running);
        },
    },
    {
        Name: "The end of the .NET program shows a message, leaves the tabs and is in the error log",
        Kind: "Apart",
        LoggedErrors: [_programEnded],

        /** Ends the program. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user);
            const app = await stage.Use(running);
            await running.Phase("AppAnswered");
            (await ProcessesOf(running, DotNetProgram)).forEach(id => process.kill(id, "SIGKILL"));
            await WaitForToast(app, "The app cannot work on the game files");
            Assert.equal(await app.Page(() => probe.All("[role=tab]").length), 1, "the tabs");
            await LookFor("the end in the error log", () => user.ErrorLog.includes(_programEnded));
            Assert.equal(user.LoggedErrors.length, 1, `the entries of ${user.ErrorLog}`);
        },
    },
    {
        Name: "The error log holds the whole crash of the .NET program as one entry",
        Kind: "Apart",
        LoggedErrors: [_programEnded],

        /** Has .NET load a file that is missing before the program. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            await stage.Launch(user, { DOTNET_STARTUP_HOOKS: Path.join(user.Home, "MissingHook.dll") });
            await LookFor("the crash in the error log", () =>
                [_programEnded, "Unhandled exception", "MissingHook.dll", "   at "].every(part =>
                    user.ErrorLog.includes(part)), () => user.ErrorLog, Limits.Load);
            Assert.equal(user.LoggedErrors.length, 1, `the entries of ${user.ErrorLog}`);
        },
    },
    {
        Name: "A start removes the program of an older version and one that is damaged",
        Kind: "Apart",
        LoggedErrors: [_systemError],

        /** Leaves a file of an older version, and empties the program after the first start. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const folder = Path.join(user.AppFolder, "Program");
            const first = await stage.Launch(user);
            await first.Phase("AppAnswered");
            const [version = ""] = readdirSync(folder);
            const [name = ""] = readdirSync(Path.join(folder, version));
            const written = statSync(Path.join(folder, version, name)).mtimeMs;
            first.Kill();
            await first.End();
            mkdirSync(Path.join(folder, "older"));
            writeFileSync(Path.join(folder, "older", name), "");
            const second = await stage.Launch(user);
            await second.Phase("AppAnswered");
            await LookFor("the end of the older program", () => readdirSync(folder).join() === version,
                () => user.ErrorLog);
            Assert.equal(statSync(Path.join(folder, version, name)).mtimeMs, written, "the time of the program");
            second.Kill();
            await second.End();
            await LookFor("an emptied program", () => {
                try {
                    writeFileSync(Path.join(folder, version, name), "");
                    return true;
                } catch (error: unknown) {
                    if (HasCode(error, ...HeldCodes)) {
                        return false;
                    }

                    throw error;
                }
            });
            await stage.Launch(user);
            await LookFor("the end of the damaged program", () => readdirSync(folder).length === 0,
                () => user.ErrorLog, Limits.Load);
            await LookFor("the error in the error log", () => user.ErrorLog.includes(_systemError));
        },
    },
    {
        Name: "An app that cannot write its data says why in a message and ends",
        Kind: "Apart",

        /** Puts a file in the place of the folder with the data. */
        async Run(stage) {
            const user = stage.NewUser();
            rmSync(user.AppFolder, { recursive: true, force: true });
            writeFileSync(user.AppFolder, "");
            const running = await stage.Launch(user);
            await Message(running);
            const text = (await running.MessageText()).replaceAll(/\s+/gu, " ");
            Assert.ok(text.includes(_notStarted), text);
            await ControlsOf(running).ClickMessageButton("OK");
            Assert.equal(await running.End(), 1, "the exit code");
            Assert.ok(running.Output.includes(_notStarted), running.Output);
        },
    },
    {
        Name: "The app goes on when an error keeps its own .NET from it, and when nobody reads its output",
        Kind: "Apart",
        LoggedErrors: [_noReader, _noFolder],

        /** Puts a file in the place of the folder with .NET, and closes the output after the splash. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            mkdirSync(Path.join(user.AppFolder, "DotNet"));
            writeFileSync(Path.join(user.AppFolder, "DotNet", DotNetVersion), "");
            const running = await stage.Launch(user);
            await running.Phase("SplashShown");
            running.Process.stdout?.destroy();
            running.Process.stderr?.destroy();
            const app = new App(running);
            await app.Window("the page over the splash", state => state.IsPageInPlace, Limits.Load);
            await PressSetupButton(app);
            // The version comes from the .NET program, which so has to run on the .NET of the computer.
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            await LookFor("both errors in the error log", () =>
                [_noReader, _noFolder].every(part => user.ErrorLog.includes(part)),
            () => user.ErrorLog);
            Assert.equal(CountOf(user.ErrorLog, _noReader), 1, "entries about the output");
        },
    },
    {
        Name: "A killed app leaves no process behind",
        Kind: "Apart",
        IsForMac: true,

        /** Ends the process of the app alone. */
        async Run(stage) {
            const running = await stage.Launch(stage.NewUserWithFiles());
            await running.Phase("AppAnswered");
            await ProcessesOf(running, DotNetProgram);
            const family = [...await running.Family(), ...await running.ProcessesOfSystem()];
            running.Process.kill("SIGKILL");
            await running.End();
            await LookFor("the end of all processes", () => family.every(({ Id: id }) => !running.IsRunning(id)),
                () => family.filter(({ Id: id }) => running.IsRunning(id)).map(({ Name: name }) => name).join(", "),
                Limits.Load);
        },
    },
    {
        Name: "Two apps that start at the same moment both show their page",
        Kind: "Apart",

        /** Starts two apps of the same user. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const apps = await Promise.all([stage.Launch(user), stage.Launch(user)]);
            await Promise.all(apps.map(app => app.Phase("UIShown")));
        },
    },
];

/** The checks that take more than a minute, which run beside those of .NET. */
export const LongChecks: readonly ICheck[] = [
    {
        Name: "An app whose page hangs before it shows offers a restart, which brings a working page",
        Kind: "Apart",
        LoggedErrors: [_noAnswer],

        /** Stops the process of the page as soon as it runs. */
        async Run(stage) {
            const running = await stage.Launch(stage.NewUserWithFiles());
            const pages = await ProcessesOf(running, _pageProcess);
            await Promise.all(pages.map(id => running.Hold(id, true)));
            const { Buttons: buttons } = await Message(running, _startLimit);
            Assert.deepEqual(buttons.toSorted(), ["Restart", "Wait"]);
            Assert.equal(running.PhaseCount("UIShown"), 0, "the page showed before the test stopped it");
            await Restart(running);
        },
    },
];