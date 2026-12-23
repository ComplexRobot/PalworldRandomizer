import Assert from "node:assert/strict";
import { test } from "node:test";
import type { DotNetState } from "../UI/Host/DotNetState.js";
import { DotNetSetup } from "./DotNetSetup.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetRelease } from "./IDotNetRelease.js";
import type { IDotNetServer } from "./IDotNetServer.js";

/** The folder into which the tests install. */
const _newFolder = "/data/new";

/** The patch that the servers of the tests offer. */
const _release: IDotNetRelease = { Version: "11.0.2", Address: "", Hash: "" };

/** Opens no page, and fails when it should. */
function OpenNothing(): Promise<void> {
    return Promise.reject(new Error("No test opens a page here."));
}

/** Folders with one .NET in each of the paths, which give each new .NET the same path. */
function Folders(...complete: readonly string[]): IDotNetFolders {
    return {
        Complete: () => Promise.resolve(complete),
        Add: () => Promise.resolve(_newFolder),
        Lacks: Assert.fail,
        LookedToday: Assert.fail,
        NoteLook: Assert.fail,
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

/** Every folder that the setup gives when none fits. */
async function AllCandidates(setup: DotNetSetup): Promise<readonly (string | null)[]> {
    const candidates: (string | null)[] = [];

    for await (const candidate of setup.Candidates()) {
        candidates.push(candidate);
    }

    return candidates;
}

/** The list of the states that the setup tells from now on. */
function StatesOf(setup: DotNetSetup): readonly DotNetState[] {
    const states: DotNetState[] = [];
    setup.Watch(state => {
        states.push(state);
    });
    return states;
}

await test("the .NET of the computer comes first, then those of the app, and then the app installs one", async () => {
    const setup = new DotNetSetup(Folders("/data/one", "/data/two"), FailingServer(), OpenNothing, Assert.fail);
    const states = StatesOf(setup);
    const candidates = setup.Candidates();

    for (const expected of [null, "/data/one", "/data/two"]) {
        Assert.equal((await candidates.next()).value, expected);
        Assert.deepEqual(states, []);
    }

    Assert.equal((await candidates.next()).value, _newFolder);
    Assert.deepEqual(states, [{ Kind: "Installing", Percent: null }]);
    setup.Fits();
    Assert.deepEqual(states.at(-1), { Kind: "Installed" });
    Assert.equal((await candidates.next()).done, true);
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
    const setup = new DotNetSetup(Folders(), server, OpenNothing, Assert.fail);
    const states = StatesOf(setup);
    await AllCandidates(setup);
    Assert.deepEqual(states.map(state => state.Kind === "Installing" ? state.Percent : state.Kind),
        [null, 0, 1, 100, null]);
});

await test("a start that finds .NET at once tells nothing", async () => {
    const setup = new DotNetSetup(Folders(), FailingServer(), OpenNothing, Assert.fail);
    const states = StatesOf(setup);
    await setup.Candidates().next();
    setup.Fits();
    Assert.deepEqual(states, []);
});

await test("a failure is told and logged, and the next try of the user installs .NET", async () => {
    const logged: string[] = [];
    const failures = [new DotNetSetupError("NoConnection", "planted"), new DotNetSetupError("WrongHash", "planted")];
    const setup = new DotNetSetup(Folders("/data/old"), FailingServer(...failures), OpenNothing, text => {
        logged.push(text);
    });
    const kinds: string[] = [];
    setup.Watch(state => {
        kinds.push(state.Kind === "Failed" ? state.Reason : state.Kind);

        if (state.Kind === "Failed") {
            setup.Retry();
        }
    });
    Assert.deepEqual(await AllCandidates(setup),
        [null, "/data/old", null, "/data/old", null, "/data/old", _newFolder]);
    Assert.deepEqual(kinds, ["Installing", "NoConnection", "Installing", "WrongHash", "Installing"]);
    Assert.equal(logged.length, 2);
    Assert.match(logged[0] ?? "", /NoConnection.*planted/);
});

await test("a watcher that comes late gets the present state", async () => {
    const setup = new DotNetSetup(Folders(), FailingServer(), OpenNothing, Assert.fail);
    Assert.deepEqual(StatesOf(setup), []);
    await AllCandidates(setup);
    Assert.deepEqual(StatesOf(setup), [{ Kind: "Installing", Percent: null }]);
});

await test("an error that no other try can cure ends the installation", async () => {
    const setup = new DotNetSetup(Folders(), FailingServer(new TypeError("planted")), OpenNothing, Assert.fail);
    await Assert.rejects(AllCandidates(setup), TypeError);
});

await test("the page for a download by hand is Microsoft's, and why it did not open is logged", async () => {
    const opened: string[] = [];
    const { promise: logged, resolve: log } = Promise.withResolvers<string>();
    const setup = new DotNetSetup(Folders(), FailingServer(), address => {
        opened.push(address);
        return Promise.reject(new Error("planted"));
    }, log);
    setup.OpenDownloadPage();
    Assert.match(await logged, /planted/);
    Assert.deepEqual(opened, ["https://dotnet.microsoft.com/download/dotnet/11.0"]);
    Assert.equal(setup.DownloadPage, opened[0]);
});