import Assert from "node:assert/strict";
import { test } from "node:test";
import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { AppProcess } from "./AppProcess.ts";
import { DotNetSetup } from "./DotNetSetup.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IAppProgram } from "./IAppProgram.js";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetServer } from "./IDotNetServer.js";
import type { IDotNetSource } from "./IDotNetSource.js";
import type { ProgramStart } from "./ProgramStart.js";
import { UnfitDotNetError } from "./UnfitDotNetError.ts";

/** The name of a .NET that the app installed, or null for the one that the launcher finds by itself. */
type Name = string | null;

/** How a program of the tests ends by its own fault. */
const _crash: Readonly<TerminatedPayload> = { code: null, signal: 6 };

/** How the program of the tests ends. */
const _end: Readonly<TerminatedPayload> = { code: 0, signal: null };

/** The .NET of the name. */
function Candidate(name: Name): IDotNetCandidate {
    const installed = name === null ? null : { Folder: name, Path: name, Mark: `${name}/mark`, Version: "" };
    return { Installed: installed, Unneeded: [] };
}

/** The name of the .NET. */
function NameOf(dotNet: IDotNetCandidate): Name {
    return dotNet.Installed?.Folder ?? null;
}

/** Gives each .NET after the other and adds its name to the list of those that were asked for. */
async function* Give(asked: Name[], names: readonly Name[]): AsyncGenerator<IDotNetCandidate, void> {
    for (const name of names) {
        asked.push(name);
        yield await Promise.resolve(Candidate(name));
    }
}

/**
 * A source that gives each .NET of the names, and adds each to the list, and the word "fits" once the program runs on
 * one. Those among the damaged ones are damaged, and are given until the source is asked about them.
 */
function Source(asked: Name[], names: readonly Name[], damaged: readonly Name[] = []): IDotNetSource {
    const found = new Set<Name>();
    return {
        DownloadPage: "",
        Watch: () => Assert.fail(),
        Retry: Assert.fail,
        OpenDownloadPage: Assert.fail,
        Candidates: () => Give(asked, names.filter(name => !found.has(name))),

        /** Adds the word. */
        Fits() {
            asked.push("fits");
        },

        /** Whether the .NET is among the damaged ones. */
        IsDamaged(dotNet) {
            const name = NameOf(dotNet);
            const isDamaged = damaged.includes(name);

            if (isDamaged) {
                found.add(name);
            }

            return Promise.resolve(isDamaged);
        },
    };
}

/** Starts the process and returns how it ended. */
async function RunToEnd(app: AppProcess): Promise<TerminatedPayload> {
    await app.Start();
    return app.Ended;
}

/** A program on the .NET that ended so, before or after its first line. */
function EndedProgram(dotNet: IDotNetCandidate, end: TerminatedPayload, hasAnswered: boolean): IAppProgram {
    return { DotNet: dotNet, HasAnswered: hasAnswered, Ended: Promise.resolve(end) };
}

/** Starts a program that runs on the one .NET alone and ends at once. */
function StartOn(fitting: Name): ProgramStart {
    return dotNet => NameOf(dotNet) === fitting ? Promise.resolve(EndedProgram(dotNet, _end, true))
        : Promise.reject(new UnfitDotNetError());
}

await test("the program starts with the first .NET that fits, and no further one is asked for", async () => {
    const asked: Name[] = [];
    const app = new AppProcess(Source(asked, ["old", null, "new"]), StartOn(null));
    Assert.deepEqual(await RunToEnd(app), _end);
    Assert.deepEqual(asked, ["old", null, "fits"]);
});

await test("the process tells whether it runs on a .NET that the app installed", async () => {
    const own = new AppProcess(Source([], [null, "own"]), StartOn("own"));
    Assert.equal(await own.RunsOnOwnDotNet(), true);
    const other = new AppProcess(Source([], [null, "own"]), StartOn(null));
    Assert.equal(await other.RunsOnOwnDotNet(), false);
});

await test("a program that ends on a damaged .NET, at once or later, starts with the next one", async () => {
    for (const hasAnswered of [false, true]) {
        const asked: Name[] = [];
        const app = new AppProcess(Source(asked, ["damaged", null], ["damaged"]), dotNet =>
            Promise.resolve(NameOf(dotNet) === null ? EndedProgram(dotNet, _end, true)
                : EndedProgram(dotNet, _crash, hasAnswered)));
        Assert.deepEqual(await RunToEnd(app), _end);
        Assert.deepEqual(asked, hasAnswered ? ["damaged", "fits", null, "fits"] : ["damaged", null, "fits"]);
    }
});

await test("another start that fails after the program ended on a damaged .NET is told", async () => {
    const app = new AppProcess(Source([], ["damaged", null], ["damaged"]), dotNet => NameOf(dotNet) === null
        ? Promise.reject(new TypeError("planted")) : Promise.resolve(EndedProgram(dotNet, _crash, true)));
    await Assert.rejects(RunToEnd(app), TypeError);
});

await test("a crash of the program on a whole .NET tries no other one and is told", async () => {
    for (const name of ["whole", null]) {
        for (const hasAnswered of [false, true]) {
            const asked: Name[] = [];
            const app = new AppProcess(Source(asked, [name, "other"]), dotNet =>
                Promise.resolve(EndedProgram(dotNet, _crash, hasAnswered)));
            Assert.deepEqual(await RunToEnd(app), _crash);
            Assert.deepEqual(asked, [name, "fits"]);
        }
    }
});

await test("the start fails when no .NET fits, and at once with any other error", async () => {
    const asked: Name[] = [];
    await Assert.rejects(new AppProcess(Source(asked, [null, "new"]), StartOn("other")).Start(), UnfitDotNetError);
    Assert.deepEqual(asked, [null, "new"]);
    const broken = new AppProcess(Source(asked, [null, "new"]), () => Promise.reject(new TypeError("planted")));
    await Assert.rejects(broken.Start(), TypeError);
    Assert.deepEqual(asked, [null, "new", null]);
});

await test("another try after a failed installation takes the .NET that the user installed meanwhile", async () => {
    let isInstalled = false;
    const noFolder: IDotNetFolders = {
        Complete: () => Promise.resolve([]),
        IsDamaged: () => Assert.fail(),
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
    const app = new AppProcess(setup, dotNet => isInstalled ? StartOn(null)(dotNet)
        : Promise.reject(new UnfitDotNetError()));
    Assert.deepEqual(await RunToEnd(app), _end);
    Assert.deepEqual(kinds, ["Installing", "Failed", "Installing", "Installed"]);
});