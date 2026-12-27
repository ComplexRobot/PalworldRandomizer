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
import type { IProgramFile } from "./IProgramFile.js";
import { ProgramEndError } from "./ProgramEndError.ts";
import type { ProgramStart } from "./ProgramStart.js";
import type { ProgramState } from "./ProgramState.js";
import { UnfitDotNetError } from "./UnfitDotNetError.ts";

/** The name of a .NET that the app installed, or null for the one that the launcher finds by itself. */
type Name = string | null;

/** How a program of the tests ends by its own fault. */
const _crash: Readonly<TerminatedPayload> = { code: null, signal: 6 };

/** How the program of the tests ends. */
const _end: Readonly<TerminatedPayload> = { code: 0, signal: null };

/** The file of the program, for a test that does not look at it. */
const _file: IProgramFile = { Provide: () => Promise.resolve([]), Remove: () => Promise.resolve() };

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
 * one, or "fails" once it did not start or ended. Those among the damaged ones are damaged, and are given until the
 * source is asked about them.
 */
function Source(asked: Name[], names: readonly Name[], damaged: readonly Name[] = []): IDotNetSource {
    const found = new Set<Name>();
    return {
        Candidates: () => Give(asked, names.filter(name => !found.has(name))),

        /** Adds the word. */
        Fits() {
            asked.push("fits");
        },

        /** Adds the word. */
        Fails() {
            asked.push("fails");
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
    return {
        DotNet: dotNet, HasAnswered: hasAnswered, Ended: Promise.resolve(end), Write: () => Promise.resolve(),
    };
}

/** Starts a program that runs on the one .NET alone and ends at once. */
function StartOn(fitting: Name): ProgramStart {
    return dotNet => NameOf(dotNet) === fitting ? Promise.resolve(EndedProgram(dotNet, _end, true))
        : Promise.reject(new UnfitDotNetError());
}

/** The list of the states that the process tells from now on, with the name of the .NET for a running program. */
function StatesOf(app: AppProcess): readonly Name[] {
    const states: Name[] = [];
    app.Watch((state: ProgramState) => {
        states.push(typeof state === "string" ? state : NameOf(state.DotNet));
    });
    return states;
}

await test("the program starts with the first .NET that fits, and no further one is asked for", async () => {
    const asked: Name[] = [];
    const app = new AppProcess(Source(asked, ["old", null, "new"]), _file, StartOn(null));
    Assert.deepEqual(await RunToEnd(app), _end);
    Assert.deepEqual(asked, ["old", null, "fits", "fails"]);
});

await test("the process tells whether it runs on a .NET that the app installed", async () => {
    const own = new AppProcess(Source([], [null, "own"]), _file, StartOn("own"));
    Assert.equal(await own.RunsOnOwnDotNet(), true);
    const other = new AppProcess(Source([], [null, "own"]), _file, StartOn(null));
    Assert.equal(await other.RunsOnOwnDotNet(), false);
});

await test("a program that ends on a damaged .NET, at once or later, starts with the next one", async () => {
    for (const hasAnswered of [false, true]) {
        const asked: Name[] = [];
        const app = new AppProcess(Source(asked, ["damaged", null], ["damaged"]), _file, dotNet =>
            Promise.resolve(NameOf(dotNet) === null ? EndedProgram(dotNet, _end, true)
                : EndedProgram(dotNet, _crash, hasAnswered)));
        Assert.deepEqual(await RunToEnd(app), _end);
        Assert.deepEqual(asked, ["damaged", ...hasAnswered ? ["fits"] : [], null, "fits", "fails"]);
    }
});

await test("a watcher gets each state of the program, also those of another start and of one that fails", async () => {
    const damaged = new AppProcess(Source([], ["damaged", "whole"], ["damaged"]), _file, dotNet =>
        Promise.resolve(EndedProgram(dotNet, _end, true)));
    const states = StatesOf(damaged);
    await RunToEnd(damaged);
    Assert.deepEqual(states, ["Waiting", "damaged", "Stopped", "Waiting", "whole", "Stopped"]);
    const unfit = new AppProcess(Source([], [null]), _file, StartOn("other"));
    const failed = StatesOf(unfit);
    await Assert.rejects(unfit.Start(), UnfitDotNetError);
    Assert.deepEqual(failed, ["Waiting", "Stopped"]);
});

await test("another start that fails after the program ended on a damaged .NET is told", async () => {
    const app = new AppProcess(Source([], ["damaged", null], ["damaged"]), _file, dotNet => NameOf(dotNet) === null
        ? Promise.reject(new TypeError("planted")) : Promise.resolve(EndedProgram(dotNet, _crash, true)));
    await Assert.rejects(RunToEnd(app), TypeError);
});

await test("a crash of the program on a whole .NET tries no other one and is told", async () => {
    for (const name of ["whole", null]) {
        const asked: Name[] = [];
        const later = new AppProcess(Source(asked, [name, "other"]), _file, dotNet =>
            Promise.resolve(EndedProgram(dotNet, _crash, true)));
        Assert.deepEqual(await RunToEnd(later), _crash);
        Assert.deepEqual(asked, [name, "fits", "fails"]);
        const early = new AppProcess(Source(asked, [name, "other"]), _file, dotNet =>
            Promise.resolve(EndedProgram(dotNet, _crash, false)));
        await Assert.rejects(early.Start(), ProgramEndError);
        Assert.deepEqual(asked, [name, "fits", "fails", name, "fails"]);
    }
});

await test("the start fails when no .NET fits, and at once with any other error", async () => {
    const asked: Name[] = [];
    const unfit = new AppProcess(Source(asked, [null, "new"]), _file, StartOn("other"));
    await Assert.rejects(unfit.Start(), UnfitDotNetError);
    Assert.deepEqual(asked, [null, "new", "fails"]);
    const broken = new AppProcess(Source(asked, [null, "new"]), _file, () => Promise.reject(new TypeError("planted")));
    await Assert.rejects(broken.Start(), TypeError);
    Assert.deepEqual(asked, [null, "new", "fails", null, "fails"]);
});

await test("the file of the program goes when it cannot be written or started, and only then", async context => {
    const failure = new Error("planted");
    const cases: readonly (readonly [IProgramFile["Provide"], ProgramStart, number])[] = [
        [() => Promise.resolve(["older"]), dotNet => StartOn(dotNet.Unneeded[0] === "older" ? null : "")(dotNet), 0],
        [() => Promise.reject(failure), StartOn(null), 1],
        [() => Promise.resolve([]), () => Promise.reject(failure), 1],
    ];

    for (const [provide, start, removals] of cases) {
        const remove = context.mock.fn(() => Promise.resolve());
        const app = new AppProcess(Source([], [null]), { Provide: provide, Remove: remove }, start);
        await (removals === 0 ? app.Start() : Assert.rejects(app.Start(), /planted/));
        Assert.equal(remove.mock.callCount(), removals);
    }
});

await test("the program waits after a failed installation until another try finds a .NET", async () => {
    let isInstalled = false;
    const noFolder: IDotNetFolders = {
        Complete: () => Promise.resolve([]),
        DamageOf: () => Assert.fail(),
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
    const app = new AppProcess(setup, _file, dotNet => isInstalled ? StartOn(null)(dotNet)
        : Promise.reject(new UnfitDotNetError()));
    const states = StatesOf(app);
    Assert.deepEqual(await RunToEnd(app), _end);
    Assert.deepEqual(kinds, ["Installing", "Failed", "Installing", "Installed", "ProgramFailed"]);
    Assert.deepEqual(states, ["Waiting", null, "Stopped"]);
});