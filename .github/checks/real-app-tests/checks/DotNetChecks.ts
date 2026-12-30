// The app downloads .NET from Microsoft, writes it to the disk and starts its program on it. A test of the logic makes
// up all three, so it cannot show that the files of Microsoft and those on the disk run.
import Assert from "node:assert/strict";
import { chmodSync, existsSync, mkdirSync, readFileSync, rmSync, truncateSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { DotNetVersion } from "../../../../PalworldRandomizer.DomRenderer/Tauri/DotNetVersion.ts";
import type { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import type { UserData } from "../driver/UserData.ts";
import { LookFor } from "../driver/Waits.ts";
import { CopyDotNet, InstallDotNet, InstalledDotNets, LibraryIn } from "./DotNetFiles.ts";
import { GameVersion, LoadedStatus, PressInPage, PressSetupButton, WaitForStatus, WaitForToast } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The most milliseconds for a download of .NET and all that follows until its program runs. */
const _installLimit = 80_000;

/** The most milliseconds in which the page may answer nothing while the app installs .NET. */
const _turnLimit = 1000;

/** The milliseconds between an answer of the page and the next question to it. */
const _askPause = 4;

/** Variables with which each request for the internet fails at once, because nothing listens on the port. */
const _offline: Readonly<Record<string, string>> = { HTTPS_PROXY: "http://127.0.0.1:9" };

/** What the error log says when the installation of .NET failed, and when that was for want of the internet. */
const _failedInstallation = ".NET could not be installed";
const _notInstalled = `${_failedInstallation} (NoConnection)`;

/** The library that is missing in a damaged .NET, and the one that is empty in another. */
const _missingLibrary = "System.Private.CoreLib.dll";
const _emptyLibrary = "System.Runtime.dll";

/** What it says about a damaged .NET. */
const _damaged = " is damaged: ";

/** What it says about the end of the .NET program, which a damaged .NET causes. */
const _programEnded = "The .NET program of the app ";

/** Microsoft's page with .NET. */
const _downloadPage = `https://dotnet.microsoft.com/download/dotnet/${DotNetVersion}`;

/** The variables that hide the .NET of the computer from the app, whose own folder for it is then empty. */
function WithoutComputerDotNet(user: UserData): Readonly<Record<string, string>> {
    const folder = Path.join(user.Home, "No NET");
    mkdirSync(folder, { recursive: true });
    return { DOTNET_ROOT: folder };
}

/** Waits until the .NET that the test accepts is the only one that the app installed. */
async function WaitForOnly(user: UserData, what: string, test: (name: string) => boolean): Promise<void> {
    await LookFor(what, () => InstalledDotNets(user).length === 1 && InstalledDotNets(user).every(test),
        () => `The user has ${InstalledDotNets(user).join(", ")}, and the error log holds ${user.ErrorLog}`,
        Limits.Load);
}

/** Waits until the program runs on the .NET that the app installs, and fails at once when the download fails. */
async function WaitForInstallation(running: RunningApp, user: UserData): Promise<void> {
    await LookFor("the program on the installed .NET", () => {
        if (user.ErrorLog.includes(_failedInstallation)) {
            throw new Error(`the installation failed: ${user.ErrorLog}`);
        }

        return running.PhaseCount("AppAnswered") > 0;
    }, () => running.Output, _installLimit);
}

/**
 * Does the act, asks the page again and again meanwhile, and gives the longest time in milliseconds that an answer
 * took. The page cannot measure this itself, because WebKit holds back the timers of a window that another one covers.
 */
async function LongestTurnDuring(app: App, act: () => Promise<void>): Promise<number> {
    let isOver = false;

    /** Asks until the act is over. */
    async function Ask(): Promise<number> {
        let longest = 0;

        while (!isOver) {
            const start = performance.now();
            await app.Page(() => null);
            longest = Math.max(longest, performance.now() - start);
            await new Promise(resolve => {
                setTimeout(resolve, _askPause);
            });
        }

        return longest;
    }

    // On Windows, the first question opens the connection to the page.
    await app.Page(() => null);
    const acted = act().finally(() => {
        isOver = true;
    });
    const longest = Ask();
    await Promise.allSettled([acted, longest]);
    await acted;
    return longest;
}

/** The checks of the .NET that the app installs, uses, updates and repairs. */
export const DotNetChecks: readonly ICheck[] = [
    {
        Name: "The app installs .NET when the computer has none, and answers the user meanwhile",
        Kind: "Alone",
        IsForMac: true,

        /** Follows the installation to its end. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user, WithoutComputerDotNet(user));
            const app = await stage.Use(running);
            await PressInPage(app, ".strip-end button:last-child");
            await app.UntilFor(Limits.Load, "the share of the download on Setup", () =>
                probe.All(".setup-section progress").some(bar => bar.hasAttribute("value")));
            const turn = await LongestTurnDuring(app, async () => {
                await Promise.all([WaitForToast(app, ".NET is installed", _installLimit),
                    WaitForInstallation(running, user)]);
            });
            Assert.ok(turn < _turnLimit, `the page answered nothing for ${String(Math.round(turn))} ms`);
            await WaitForOnly(user, "the installed .NET", () => true);
            Assert.equal(user.ErrorLog, "", "the error log");
        },
    },
    {
        Name: "An installed .NET serves a start without the internet, and the error log says that no update came",
        Kind: "Apart",
        LoggedErrors: [_notInstalled],

        /** Starts with a .NET of the app alone. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            InstallDotNet(user, "kept");
            const running = await stage.Launch(user, { ...WithoutComputerDotNet(user), ..._offline });
            await running.Phase("AppAnswered");
            await LookFor("the error in the error log", () => user.ErrorLog.includes(_notInstalled));
            Assert.deepEqual(InstalledDotNets(user), ["kept"], "the installed .NET");
        },
    },
    {
        Name: "A start puts the newest patch of .NET beside an older one, and the next start removes the older one",
        Kind: "Apart",
        LoggedErrors: [_notInstalled],

        /** Starts twice with a .NET that has the name of an old patch. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            InstallDotNet(user, "older", `${DotNetVersion}.0`);
            const variables = WithoutComputerDotNet(user);
            const running = await stage.Launch(user, variables);
            await running.Phase("AppAnswered");
            await LookFor("a second .NET", () => InstalledDotNets(user).length === 2, () => user.ErrorLog,
                _installLimit);
            Assert.ok(InstalledDotNets(user).includes("older"), "the .NET of the running app");
            running.Kill();
            await running.End();
            const next = await stage.Launch(user, { ...variables, ..._offline });
            await next.Phase("AppAnswered");
            await WaitForOnly(user, "the newest .NET alone", name => name !== "older");
        },
    },
    {
        Name: "A start with a missing library of .NET installs a new .NET, works with it and removes the damaged one",
        Kind: "Apart",
        LoggedErrors: [_damaged, _programEnded],

        /** Follows the installation to its end. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            rmSync(LibraryIn(InstallDotNet(user, "damaged"), _missingLibrary));
            const running = await stage.Launch(user, WithoutComputerDotNet(user));
            await WaitForInstallation(running, user);
            await WaitForOnly(user, "the new .NET alone", name => name !== "damaged");
            Assert.ok(user.ErrorLog.includes(`${_missingLibrary} cannot be read: `), user.ErrorLog);
        },
    },
    {
        Name: "A start with an empty library of .NET finds the damage and installs a new .NET",
        Kind: "Apart",
        LoggedErrors: [_damaged, _programEnded],

        /** Ends the app at the start of the installation, whose rest is the same as with a missing library. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            truncateSync(LibraryIn(InstallDotNet(user, "damaged"), _emptyLibrary));
            const running = await stage.Launch(user, WithoutComputerDotNet(user));
            const app = await stage.Use(running);
            await PressSetupButton(app);
            // Setup shows the share only during the download, which can end before the driver sees the error log.
            const share = app.UntilFor(_installLimit, "the installation with the share of its download on Setup", () =>
                probe.All(".dotnet-title").length > 0
                && probe.All(".setup-section progress").some(bar => bar.hasAttribute("value")));
            const end = running.Phase("AppAnswered", 1, _installLimit).then(async () => {
                // The page answers this after it told the share, when it showed one.
                await app.Page(() => null);
                throw new Error("the new .NET ran before Setup showed the share of its download");
            });
            await Promise.race([share, end]);
            await LookFor("the damage in the error log", () => user.ErrorLog.includes(`${_emptyLibrary} changed.`),
                () => user.ErrorLog, Limits.Load);
        },
    },
    {
        Name: "Without .NET and the internet, the app offers another try, which takes a .NET that the user installed",
        Kind: "Apart",
        LoggedErrors: [_notInstalled],

        /** Installs .NET by hand while the app runs. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const variables = WithoutComputerDotNet(user);
            const opened = Path.join(user.Home, "opened.txt");
            const programs = Path.join(user.Home, "Programs");
            mkdirSync(programs);
            // Linux opens a page through this program, which here writes down the address.
            writeFileSync(Path.join(programs, "xdg-open"), `#!/bin/sh\necho "$1" > '${opened}'\n`);
            chmodSync(Path.join(programs, "xdg-open"), 0o755);
            const running = await stage.Launch(user, { ...variables, ..._offline,
                PATH: `${programs}${Path.delimiter}${process.env.PATH ?? ""}` });
            const app = await stage.Use(running);
            await app.UntilFor(Limits.Load, "a toast with both ways out", () =>
                ["Try again", "Open download page"].every(name => probe.Named(".toast button", name)));
            await LookFor("the error in the error log", () => user.ErrorLog.includes(_notInstalled));

            if (process.platform === "linux") {
                await PressInPage(app, ".toast button", "Open download page");
                await LookFor(`the opened page ${_downloadPage}`, () =>
                    existsSync(opened) && readFileSync(opened, "utf8").trim() === _downloadPage);
            }

            await PressInPage(app, ".close-toast");
            await PressSetupButton(app);
            await WaitForStatus(app, "Waiting for .NET, which tests the files.");
            CopyDotNet(variables.DOTNET_ROOT ?? "");
            await PressInPage(app, ".setup-section button", "Try again");
            await running.Phase("AppAnswered");
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            await app.Until("no section about .NET", () => probe.All(".dotnet-title").length === 0);
            Assert.deepEqual(InstalledDotNets(user), [], "what the app installed");
        },
    },
];