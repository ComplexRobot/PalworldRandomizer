import Assert from "node:assert/strict";
import { chmodSync, mkdirSync, readFileSync, rmSync, truncateSync, writeFileSync } from "node:fs";
import Path from "node:path";
import type { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import type { UserData } from "../driver/UserData.ts";
import { LookFor } from "../driver/Waits.ts";
import { CopyDotNet, InstallDotNet, InstalledDotNets, LibraryIn } from "./DotNetFiles.ts";
import { GameVersion, LoadedStatus, PressInPage, WaitForStatus, WaitForToast } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The most milliseconds for a download of .NET and all that follows until its program runs. */
const _installLimit = 80_000;

/** Variables with which each request for the internet fails at once, because nothing listens on the port. */
const _offline: Readonly<Record<string, string>> = { HTTPS_PROXY: "http://127.0.0.1:9" };

/** What the error log says when the installation of .NET failed, and when that was for want of the internet. */
const _failedInstallation = ".NET could not be installed";
const _notInstalled = `${_failedInstallation} (NoConnection)`;

/** What it says about a damaged .NET. */
const _damaged = " is damaged: ";

/** What it says about the end of the .NET program, which a damaged .NET causes. */
const _programEnded = "The .NET program of the app ";

/** Microsoft's page with .NET. */
const _downloadPage = "https://dotnet.microsoft.com/download/dotnet/11.0";

/** The variables that hide the .NET of the computer from the app, whose own folder for it is then empty. */
function WithoutComputerDotNet(user: UserData): Readonly<Record<string, string>> {
    const folder = Path.join(user.Home, "No NET");
    mkdirSync(folder, { recursive: true });
    return { DOTNET_ROOT: folder };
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

/** The checks of the .NET that the app installs, uses, updates and repairs. */
export const DotNetChecks: readonly ICheck[] = [
    {
        Name: "The app installs .NET when the computer has none, and answers the user meanwhile",
        Kind: "Apart",

        /** Follows the installation to its end. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user, WithoutComputerDotNet(user));
            const app = await stage.Use(running);
            const told = WaitForToast(app, ".NET is installed");
            await PressInPage(app, ".strip-button[data-next]");
            await app.Until("a second tab", () => probe.All("[role=tab]").length === 2);
            await WaitForInstallation(running, user);
            await told;
        },
    },
    {
        Name: "An installed .NET serves a start without the internet",
        Kind: "Apart",
        LoggedErrors: [_notInstalled],

        /** Starts with a .NET of the app alone. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            InstallDotNet(user, "kept");
            const running = await stage.Launch(user, { ...WithoutComputerDotNet(user), ..._offline });
            await running.Phase("AppAnswered");
        },
    },
    {
        Name: "A start puts the newest patch of .NET beside an older one, and the next start works",
        Kind: "Apart",
        LoggedErrors: [_notInstalled],

        /** Starts twice with a .NET that has the name of an old patch. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            InstallDotNet(user, "older", "11.0.0");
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
        },
    },
    {
        Name: "A start with a missing library of .NET installs a new .NET and works with it",
        Kind: "Apart",
        LoggedErrors: [_damaged, _programEnded],

        /** Follows the installation to its end. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            rmSync(LibraryIn(InstallDotNet(user, "damaged"), "System.Private.CoreLib.dll"));
            const running = await stage.Launch(user, WithoutComputerDotNet(user));
            await WaitForInstallation(running, user);
        },
    },
    {
        Name: "A start with an empty library of .NET finds the damage and installs a new .NET",
        Kind: "Apart",
        LoggedErrors: [_damaged, _programEnded],

        /** Ends the app at the start of the installation, whose rest is the same as with a missing library. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            truncateSync(LibraryIn(InstallDotNet(user, "damaged"), "System.Runtime.dll"));
            const app = await stage.Start(user, WithoutComputerDotNet(user));
            await LookFor("the damage in the error log", () => user.ErrorLog.includes(_damaged), () => user.ErrorLog,
                Limits.Load);
            await PressInPage(app, ".strip-end button:last-child");
            await app.UntilFor(Limits.Load, "the installation with the share of its download on Setup", () =>
                probe.All(".dotnet-title").length > 0
                && probe.All(".setup-section progress").some(bar => bar.hasAttribute("value")));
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
                await LookFor(`the opened page ${_downloadPage}`, () => {
                    try {
                        return readFileSync(opened, "utf8").trim() === _downloadPage;
                    } catch {
                        return false;
                    }
                });
            }

            await PressInPage(app, ".close-toast");
            await PressInPage(app, ".strip-end button:last-child");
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