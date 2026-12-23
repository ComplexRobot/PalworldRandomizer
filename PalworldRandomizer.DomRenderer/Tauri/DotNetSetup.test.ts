import Assert from "node:assert/strict";
import { test } from "node:test";
import type { DotNetState } from "../UI/Host/DotNetState.js";
import type { DotNetDownload } from "./DotNetDownload.js";
import { DotNetSetup } from "./DotNetSetup.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IDotNetFolders } from "./IDotNetFolders.js";

/** The folder into which the tests install. */
const _newFolder = "/data/new";

/** Folders with one .NET in each of the paths, which give each new .NET the same path. */
function Folders(...complete: readonly string[]): IDotNetFolders {
    return { Complete: () => Promise.resolve(complete), Add: () => Promise.resolve(_newFolder) };
}

/** A download that fails with each of the errors and then brings no file. */
function FailingDownload(...errors: readonly Error[]): DotNetDownload {
    const left = [...errors];
    return () => {
        const error = left.shift();
        return error === undefined ? Promise.resolve([]) : Promise.reject(error);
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
    const setup = new DotNetSetup(Folders("/data/one", "/data/two"), FailingDownload(), Assert.fail);
    const states = StatesOf(setup);
    const candidates = setup.Candidates();

    for (const expected of [null, "/data/one", "/data/two"]) {
        Assert.equal((await candidates.next()).value, expected);
        Assert.deepEqual(states, []);
    }

    Assert.equal((await candidates.next()).value, _newFolder);
    Assert.deepEqual(states, [{ Kind: "Installing", Percent: null }, { Kind: "Installed" }]);
    Assert.equal((await candidates.next()).done, true);
});

await test("each new percentage is told once", async () => {
    const setup = new DotNetSetup(Folders(), progressed => {
        [null, 0, 0, 1, 1, 100, null].forEach(progressed);
        return Promise.resolve([]);
    }, Assert.fail);
    const states = StatesOf(setup);
    await AllCandidates(setup);
    Assert.deepEqual(states.map(state => state.Kind === "Installing" ? state.Percent : state.Kind),
        [null, 0, 1, 100, null, "Installed"]);
});

await test("a failure is told and logged, and the next try of the user installs .NET", async () => {
    const logged: string[] = [];
    const failures = [new DotNetSetupError("NoConnection", "planted"), new DotNetSetupError("WrongHash", "planted")];
    const setup = new DotNetSetup(Folders(), FailingDownload(...failures), text => {
        logged.push(text);
    });
    const kinds: string[] = [];
    setup.Watch(state => {
        kinds.push(state.Kind === "Failed" ? state.Reason : state.Kind);

        if (state.Kind === "Failed") {
            setup.Retry();
        }
    });
    Assert.deepEqual(await AllCandidates(setup), [null, _newFolder]);
    Assert.deepEqual(kinds, ["Installing", "NoConnection", "Installing", "WrongHash", "Installing", "Installed"]);
    Assert.equal(logged.length, 2);
    Assert.match(logged[0] ?? "", /NoConnection.*planted/);
});

await test("a watcher that comes late gets the present state", async () => {
    const setup = new DotNetSetup(Folders(), FailingDownload(), Assert.fail);
    Assert.deepEqual(StatesOf(setup), []);
    await AllCandidates(setup);
    Assert.deepEqual(StatesOf(setup), [{ Kind: "Installed" }]);
});

await test("an error that no other try can cure ends the installation", async () => {
    const setup = new DotNetSetup(Folders(), FailingDownload(new TypeError("planted")), Assert.fail);
    await Assert.rejects(AllCandidates(setup), TypeError);
});