import Assert from "node:assert/strict";
import { test } from "node:test";
import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { AppProcess } from "./AppProcess.ts";
import { DotNetSetup } from "./DotNetSetup.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetServer } from "./IDotNetServer.js";
import type { IDotNetSource } from "./IDotNetSource.js";
import { MissingDotNetError } from "./MissingDotNetError.ts";
import type { ProgramStart } from "./ProgramStart.js";

/** A folder to try for .NET, or null for the places of the computer. */
type Folder = string | null;

/** How the program of the tests ends. */
const _end: Readonly<TerminatedPayload> = { code: 0, signal: null };

/** Gives the folders one after the other and adds each to the list of those that were asked for. */
async function* Give(asked: Folder[], folders: readonly Folder[]): AsyncGenerator<Folder, void> {
    for (const folder of folders) {
        asked.push(folder);
        yield await Promise.resolve(folder);
    }
}

/** A source that gives the folders, and adds each to the list, and the word "fits" once the program runs on one. */
function Source(asked: Folder[], ...folders: readonly Folder[]): IDotNetSource {
    return {
        DownloadPage: "",
        Watch: () => Assert.fail(),
        Retry: Assert.fail,
        OpenDownloadPage: Assert.fail,
        Candidates: () => Give(asked, folders),

        /** Adds the word. */
        Fits() {
            asked.push("fits");
        },
    };
}

/** Starts the process and returns how it ended. */
async function RunToEnd(app: AppProcess): Promise<TerminatedPayload> {
    await app.Start();
    return app.Ended;
}

/** Starts a program that finds .NET in the one folder alone, adds each line to the list and ends after that many. */
function StartIn(fitting: Folder, lines: string[] = [], lastLine = 0): ProgramStart {
    return folder => {
        if (folder !== fitting) {
            return Promise.reject(new MissingDotNetError());
        }

        const { promise: ended, resolve: end } = Promise.withResolvers<TerminatedPayload>();

        if (lastLine === 0) {
            end(_end);
        }

        return Promise.resolve({
            DotNetFolder: folder,
            Ended: ended,

            /** Adds the line to the list. */
            WriteLine(line: string) {
                if (lines.push(line) === lastLine) {
                    end(_end);
                }

                return Promise.resolve();
            },
        });
    };
}

await test("the program starts with the first folder that fits, and no further one is asked for", async () => {
    const asked: Folder[] = [];
    const app = new AppProcess(Source(asked, null, "/data/old", "/data/new"), StartIn("/data/old"));
    Assert.deepEqual(await RunToEnd(app), _end);
    Assert.deepEqual(asked, [null, "/data/old", "fits"]);
});

await test("the process tells whether it runs on a .NET that the app installed", async () => {
    const own = new AppProcess(Source([], null, "/data/own"), StartIn("/data/own"));
    Assert.equal(await own.RunsOnOwnDotNet(), true);
    const other = new AppProcess(Source([], null, "/data/own"), StartIn(null));
    Assert.equal(await other.RunsOnOwnDotNet(), false);
});

await test("the errors of the page wait for the program and reach it once, in their order", async () => {
    const asked: Folder[] = [];
    const lines: string[] = [];
    const app = new AppProcess(Source(asked, null, "/data/new"), StartIn("/data/new", lines, 2));
    app.ReportError("first\nline");
    app.ReportError("second");
    Assert.deepEqual(await RunToEnd(app), _end);
    Assert.deepEqual(lines, ["\"first\\nline\"", "\"second\""]);
    Assert.deepEqual(asked, [null, "/data/new", "fits"]);
});

await test("the start fails when no folder fits, and at once with any other error", async () => {
    const asked: Folder[] = [];
    await Assert.rejects(new AppProcess(Source(asked, null, "/data/new"), StartIn("/data/other")).Start(),
        MissingDotNetError);
    Assert.deepEqual(asked, [null, "/data/new"]);
    const broken = new AppProcess(Source(asked, null, "/data/new"), () => Promise.reject(new TypeError("planted")));
    await Assert.rejects(broken.Start(), TypeError);
    Assert.deepEqual(asked, [null, "/data/new", null]);
});

await test("another try after a failed installation takes the .NET that the user installed meanwhile", async () => {
    let isInstalled = false;
    const noFolder: IDotNetFolders = {
        Complete: () => Promise.resolve([]),
        Add: () => Assert.fail(),
        Lacks: Assert.fail,
        LookedToday: Assert.fail,
        NoteLook: Assert.fail,
    };
    const offline: IDotNetServer = {
        Newest: () => Promise.reject(new DotNetSetupError("NoConnection", "planted")),
        Load: () => Assert.fail(),
    };
    const setup = new DotNetSetup(noFolder, offline, Assert.fail, () => undefined);
    const kinds: string[] = [];
    setup.Watch(state => {
        kinds.push(state.Kind);

        if (state.Kind === "Failed") {
            isInstalled = true;
            setup.Retry();
        }
    });
    const app = new AppProcess(setup, folder => isInstalled ? StartIn(null)(folder)
        : Promise.reject(new MissingDotNetError()));
    Assert.deepEqual(await RunToEnd(app), _end);
    Assert.deepEqual(kinds, ["Installing", "Failed", "Installing", "Installed"]);
});