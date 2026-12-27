import Assert from "node:assert/strict";
import { test } from "node:test";
import type { DotNetState } from "../UI/Host/DotNetState.js";
import { CollectErrors } from "../RendererTests/CollectErrors.ts";
import { DotNetSetup } from "./DotNetSetup.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetRelease } from "./IDotNetRelease.js";
import type { IDotNetServer } from "./IDotNetServer.js";
import type { IInstalledDotNet } from "./IInstalledDotNet.js";

/** The name of the .NET that the tests install. */
const _newName = "new";

/** What stands for the .NET that the launcher finds by itself. */
const _system = "system";

/** The patch that the servers of the tests offer. */
const _release: IDotNetRelease = { Version: "11.0.2", Address: "", Hash: "" };

/** Opens no page, and fails when it should. */
function OpenNothing(): Promise<void> {
    return Promise.reject(new Error("No test opens a page here."));
}

/** The .NET of the name, which starts with its version, or of the patch that the servers offer. */
function Installed(name: string): IInstalledDotNet {
    const [version = ""] = name === _newName ? [_release.Version] : name.split(" ");
    return { Folder: name, Path: `/data/${name}`, Mark: `/data/${name}/mark`, Version: version };
}

/** Folders with a .NET of each name, the newest first. Those whose names stand in the list of the damaged ones are. */
function Folders(names: readonly string[], damaged: readonly string[] = []): IDotNetFolders {
    const complete = names.map(Installed);
    return {
        Complete: () => Promise.resolve([...complete]),
        DamageOf: installed => Promise.resolve(damaged.includes(installed.Folder) ? "planted" : null),
        Lacks: Assert.fail,
        LookedToday: Assert.fail,
        NoteLook: Assert.fail,

        /** Adds the .NET of the patch before the others. */
        Add() {
            complete.unshift(Installed(_newName));
            return Promise.resolve(Installed(_newName));
        },
    };
}

/** A server whose downloads fail with each of the errors and then bring no file. */
function FailingServer(...errors: readonly Error[]): IDotNetServer {
    const left = [...errors];
    return {
        Newest: () => Promise.resolve(_release),

        /** Fails with the next error, if one is left. */
        Load() {
            const error = left.shift();
            return error === undefined ? Promise.resolve([]) : Promise.reject(error);
        },
    };
}

/** The name of the .NET of the candidate. */
function NameOf(candidate: IDotNetCandidate): string {
    return candidate.Installed?.Folder ?? _system;
}

/** The names of what the setup gives when none works, in their order, until it has given as many. */
async function Given(setup: DotNetSetup, count: number): Promise<readonly string[]> {
    const names: string[] = [];

    for await (const candidate of setup.Candidates()) {
        if (names.push(NameOf(candidate)) === count) {
            break;
        }
    }

    return names;
}

/** Has the setup try again after each failure until it told as many, and returns the reasons once it did. */
function RetryUntil(setup: DotNetSetup, count: number): Promise<readonly string[]> {
    const reasons: string[] = [];
    return new Promise(resolve => {
        setup.Watch(state => {
            if (state.Kind !== "Failed") {
                return;
            }

            if (reasons.push(state.Reason) === count) {
                resolve(reasons);
            } else {
                setup.Retry();
            }
        });
    });
}

/** The list of the states that the setup tells from now on. */
function StatesOf(setup: DotNetSetup): readonly DotNetState[] {
    const states: DotNetState[] = [];
    setup.Watch(state => {
        states.push(state);
    });
    return states;
}

await test("each .NET of the app comes first, then that of the computer, and then the app installs one", async () => {
    const setup = new DotNetSetup(Folders(["11.0.1 a", "11.0.1 b"]), FailingServer(), OpenNothing, Assert.ifError);
    const states = StatesOf(setup);
    const candidates = setup.Candidates();

    for (const expected of ["11.0.1 a", "11.0.1 b", _system]) {
        Assert.equal(NameOf((await candidates.next()).value), expected);
        Assert.deepEqual(states, []);
    }

    Assert.equal(NameOf((await candidates.next()).value), _newName);
    Assert.deepEqual(states, [{ Kind: "Installing", Percent: null }]);
    setup.Fits();
    Assert.deepEqual(states.at(-1), { Kind: "Installed" });
    setup.Fails();
    Assert.deepEqual(states.at(-1), { Kind: "ProgramFailed" });
});

await test("a start tells which .NET of the app is older or did not work, and none of the same patch", async () => {
    const [first, second, third] = ["11.0.10 a", "11.0.10 b", "11.0.9"] as const;
    const setup = new DotNetSetup(Folders([first, second, third]), FailingServer(), OpenNothing, Assert.ifError);
    const candidates = setup.Candidates();

    for (const unneeded of [[third], [first, third], [first, second], [first, second, third]]) {
        const { value: candidate } = await candidates.next();
        Assert.deepEqual(candidate.Unneeded, unneeded.map(name => Installed(name).Mark));
    }
});

await test("each new percentage is told once", async () => {
    const server: IDotNetServer = {
        Newest: () => Promise.resolve(_release),

        /** Tells some percentages twice. */
        Load(...request) {
            const [, progressed] = request;
            [null, 0, 0, 1, 1, 100, null].forEach(progressed);
            return Promise.resolve([]);
        },
    };
    const setup = new DotNetSetup(Folders([]), server, OpenNothing, Assert.ifError);
    const states = StatesOf(setup);
    await Given(setup, 2);
    Assert.deepEqual(states.map(state => state.Kind === "Installing" ? state.Percent : state.Kind),
        [null, 0, 1, 100, null]);
});

await test("a start that finds .NET at once tells nothing", async () => {
    const setup = new DotNetSetup(Folders([]), FailingServer(), OpenNothing, Assert.ifError);
    const states = StatesOf(setup);
    await setup.Candidates().next();
    setup.Fits();
    setup.Fails();
    Assert.deepEqual(states, []);
});

await test("a failure is told and logged, and the next try of the user installs .NET", async () => {
    const errors = CollectErrors();
    const failures = [new DotNetSetupError("NoConnection", "planted"), new DotNetSetupError("WrongHash", "planted")];
    const setup = new DotNetSetup(Folders([]), FailingServer(...failures), OpenNothing, errors.Log);
    const kinds: string[] = [];
    setup.Watch(state => {
        kinds.push(state.Kind === "Failed" ? state.Reason : state.Kind);

        if (state.Kind === "Failed") {
            setup.Retry();
        }
    });
    Assert.deepEqual(await Given(setup, 4), [_system, _system, _system, _newName]);
    Assert.deepEqual(kinds, ["Installing", "NoConnection", "Installing", "WrongHash", "Installing"]);
    Assert.equal(errors.Texts.length, 2);
    Assert.match(errors.Texts[0] ?? "", /NoConnection.*planted/);
});

await test("a damaged .NET is replaced by a new one of the same patch, and no later caller gets it", async () => {
    const name = "11.0.2 old";
    const errors = CollectErrors();
    const setup = new DotNetSetup(Folders([name], [name]), FailingServer(), OpenNothing, errors.Log);
    Assert.equal(await setup.IsDamaged({ Installed: Installed(name), Unneeded: [] }), true);
    Assert.deepEqual(await Given(setup, 2), [_system, _newName]);
    Assert.equal(await setup.IsDamaged({ Installed: null, Unneeded: [] }), false);
    Assert.deepEqual(errors.Texts, [`The .NET in /data/${name} is damaged: planted`]);
});

await test("a .NET that cannot be read is logged once and left out, and the next start may remove it", async () => {
    const errors = CollectErrors();
    const unreadable: IInstalledDotNet = { ...Installed("unreadable"), Version: "", Fault: "planted" };
    const folders = { ...Folders([]), Complete: () => Promise.resolve([Installed("11.0.1"), unreadable]) };
    const setup = new DotNetSetup(folders, FailingServer(), OpenNothing, errors.Log);
    const candidates = setup.Candidates();

    for (const expected of ["11.0.1", _system, _newName]) {
        const { value: candidate } = await candidates.next();
        Assert.equal(NameOf(candidate), expected);
        Assert.ok(candidate.Unneeded.includes(unreadable.Mark));
    }

    Assert.deepEqual(errors.Texts, ["The .NET in /data/unreadable cannot be read: planted"]);
});

await test("a start goes on when the folder of the app's .NET cannot be read, and tells a failed save", async () => {
    const errors = CollectErrors();
    const folders: IDotNetFolders = {
        ...Folders([]),
        Complete: () => Promise.reject(new Error("planted")),
        Add: () => Promise.reject(new DotNetSetupError("NotSaved", "planted")),
    };
    const setup = new DotNetSetup(folders, FailingServer(), OpenNothing, errors.Log);
    const told = RetryUntil(setup, 1);
    const candidates = setup.Candidates();
    Assert.equal(NameOf((await candidates.next()).value), _system);
    Assert.equal(errors.Texts.length, 1);
    Assert.match(errors.Texts[0] ?? "", /planted/);
    const next = candidates.next();
    Assert.deepEqual(await told, ["NotSaved"]);
    setup.Retry();
    Assert.equal(NameOf((await next).value), _system);
});

await test("a new .NET that does not work is told, and the app installs none until the user tries again", async () => {
    for (const damaged of [[], [_newName]]) {
        const setup = new DotNetSetup(Folders([], damaged), FailingServer(), OpenNothing, () => undefined);
        const told = RetryUntil(setup, 2);
        const given = Given(setup, 7);
        Assert.deepEqual(await told, ["Unusable", "Unusable"]);
        setup.Retry();
        Assert.deepEqual(await given, [_system, _newName, _system, _system, _newName, _system, _system]);
    }
});

await test("a whole .NET that does not work is replaced by a newer patch alone", async () => {
    const older = new DotNetSetup(Folders(["11.0.1"]), FailingServer(), OpenNothing, Assert.ifError);
    Assert.deepEqual(await Given(older, 3), ["11.0.1", _system, _newName]);
    const same = new DotNetSetup(Folders(["11.0.2"]), FailingServer(), OpenNothing, () => undefined);
    const told = RetryUntil(same, 1);
    const given = Given(same, 4);
    Assert.deepEqual(await told, ["Unusable"]);
    same.Retry();
    Assert.deepEqual(await given, ["11.0.2", _system, _system, _newName]);
});

await test("a watcher that comes late gets the present state", async () => {
    const setup = new DotNetSetup(Folders([]), FailingServer(), OpenNothing, Assert.ifError);
    Assert.deepEqual(StatesOf(setup), []);
    await Given(setup, 2);
    Assert.deepEqual(StatesOf(setup), [{ Kind: "Installing", Percent: null }]);
});

await test("each watcher gets every state until its watch ends", async () => {
    const setup = new DotNetSetup(Folders([]), FailingServer(), OpenNothing, Assert.ifError);
    const ended: DotNetState[] = [];
    const first = StatesOf(setup);
    const second = StatesOf(setup);
    const endWatch = setup.Watch(state => {
        ended.push(state);
    });
    await Given(setup, 2);
    endWatch();
    setup.Fits();
    const states: readonly DotNetState[] = [{ Kind: "Installing", Percent: null }, { Kind: "Installed" }];
    Assert.deepEqual([first, second, ended], [states, states, states.slice(0, 1)]);
});

await test("an error that no other try can cure ends the installation", async () => {
    const setup = new DotNetSetup(Folders([]), FailingServer(new TypeError("planted")), OpenNothing, Assert.ifError);
    await Assert.rejects(Given(setup, 2), TypeError);
});

await test("the page for a download by hand is Microsoft's, and why it did not open is logged", async () => {
    const opened: string[] = [];
    const { promise: logged, resolve: log } = Promise.withResolvers<unknown>();
    const setup = new DotNetSetup(Folders([]), FailingServer(), address => {
        opened.push(address);
        return Promise.reject(new Error("planted"));
    }, log);
    setup.OpenDownloadPage();
    Assert.match(String(await logged), /planted/);
    Assert.deepEqual(opened, ["https://dotnet.microsoft.com/download/dotnet/11.0"]);
    Assert.equal(setup.DownloadPage, opened[0]);
});