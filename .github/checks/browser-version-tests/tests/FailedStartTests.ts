import { BrowserNames } from "../../host-questions/BrowserName.ts";
import type { IServerFaults } from "../driver/IServerFaults.ts";
import type { IVersionTest } from "../driver/IVersionTest.ts";
import type { Toast } from "../driver/Toast.ts";
import { EndStart } from "../page/EndStart.ts";
import type { PageChange } from "../page/PageChange.ts";
import { RefuseMemoryLikeChromium, RefuseMemoryLikeSafari } from "../page/RefuseMemory.ts";
import { DotNetScript } from "./DotNetScript.ts";
import { Chromium } from "./Engines.ts";
import { Status, Toasts } from "./Texts.ts";

/** A cause for which .NET does not start. */
interface IFailedStart {
    /** The cause, for the name of the test. */
    readonly Cause: string;

    /** The engines in which the test runs. */
    readonly Engines: IVersionTest["Engines"];

    /** What the server does wrong. */
    readonly Faults?: IServerFaults;

    /** What the page does wrong. */
    readonly Changes?: readonly PageChange[];

    /** What the error log then holds, and which uncaught errors may come. */
    readonly Errors: RegExp;

    /** In how many entries at least. */
    readonly Entries: number;

    /** The only toast. */
    readonly Toast: Toast;
}

/** Each cause for which .NET does not start. */
const _failures: readonly IFailedStart[] = [{
    Cause: "its script is missing",
    Engines: Chromium,
    Faults: { Refused: DotNetScript },
    Errors: /dotnet\.js/,
    Entries: 1,
    Toast: Toasts.NotLoaded,
}, {
    // .NET ends its start at one error about the file, and leaves another to the page.
    Cause: "one of its assemblies is missing",
    Engines: Chromium,
    Faults: { Refused: /^System\.Private\.CoreLib\..*wasm$/ },
    Errors: /download '|Failed to fetch/,
    Entries: 2,
    Toast: Toasts.NotLoaded,
}, {
    Cause: "the connection breaks in the middle of its largest file",
    Engines: BrowserNames,
    Faults: { Broken: /^dotnet\.native\..*wasm$/ },
    Errors: /download '|Failed to fetch|Load failed|The operation was aborted/,
    Entries: 1,
    Toast: Toasts.NotLoaded,
}, {
    Cause: "Chromium refuses its memory",
    Engines: Chromium,
    Changes: [RefuseMemoryLikeChromium],
    Errors: /memory/,
    Entries: 1,
    Toast: Toasts.NoMemory,
}, {
    Cause: "Safari refuses its memory",
    Engines: Chromium,
    Changes: [RefuseMemoryLikeSafari],
    Errors: /memory/,
    Entries: 1,
    Toast: Toasts.NoMemory,
}, {
    Cause: "it ends before the page has it",
    Engines: Chromium,
    Changes: [EndStart],
    Errors: /\.NET ended/,
    Entries: 1,
    Toast: Toasts.NotStarted,
}];

/** The tests of a .NET that does not start. */
const _dotNetTests: readonly IVersionTest[] = _failures.map((failure): IVersionTest => ({
    Name: `The app says what to do when .NET does not start because ${failure.Cause}`,
    Engines: failure.Engines,
    Faults: failure.Faults ?? {},
    Changes: failure.Changes ?? [],
    Errors: failure.Errors,

    /** Chooses files in an app whose .NET does not start. */
    async Run({ Visit: visit, Setup: setup, Messages: messages, Log: log, Files: files }) {
        await visit.Start();
        await setup.GiveBoth(files);
        await setup.Says("Setup without .NET", Status.Stopped);
        await log.HasAtLeast("the cause", failure.Errors, failure.Entries);
        await messages.Show("the toasts without .NET", [failure.Toast]);

        if (failure.Changes?.includes(EndStart) === true) {
            await visit.Shows("an end of .NET before the page had it", () => window.HadRuntime, false);
        }
    },
}));

/** The tests of an app without one of the files of its UI. */
const _uiTests: readonly IVersionTest[] = ["Host.js", "StartUI.js", "UI.css"].map((name): IVersionTest => ({
    Name: `The splash tells the user to reload the page when ${name} is missing`,
    Engines: Chromium,
    Faults: { Refused: new RegExp(`^${name.replace(".", "\\.")}$`) },
    Errors: new RegExp(name.replace(".", "\\.")),

    /** Opens the app, whose splash stays. */
    async Run({ Visit: visit, Log: log, Server: server }) {
        await visit.Page.goto(visit.Address);

        // The page of a first visit can show the splash before it reloads itself, so the log comes first. The script
        // that keeps the log cannot tell of itself.
        if (name !== "Host.js") {
            await log.HasAtLeast("the missing file", name, 1);
        }

        await visit.Shows("the splash", () => document.querySelector<HTMLElement>(".splash:not(.splash-close)")
            ?.innerText.split("\n").filter(line => line !== ""),
        ["Palworld Randomizer", "The app could not start. Reload the page."]);
        await visit.Page.waitForLoadState("load");
        await visit.BecomesIdle();
        visit.Holds("requests for .NET", server.Paths.filter(path => path.includes("/_framework/")), []);
    },
}));

/**
 * The tests of a start that fails. A test of the logic loads no file from a server and starts no .NET, so it shows
 * neither which errors a browser and .NET give for each cause nor how many of them reach the page.
 */
export const FailedStartTests: readonly IVersionTest[] = [..._dotNetTests, ..._uiTests];