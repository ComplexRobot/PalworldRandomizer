import Assert from "node:assert/strict";
import { mock, test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import type { INoticesState } from "./INoticesState.ts";
import { LicensesCommands } from "./LicensesCommands.ts";
import { NewLicenses } from "./TestLicenses.ts";

/** The licenses that the tests load. */
const _notices = "planted 1.0.0 (MIT)";

/** The state without licenses, before a load and while one runs. */
const _notLoaded: INoticesState = { Text: null, HasFailed: false };

/** The state with the licenses. */
const _loaded: INoticesState = { Text: _notices, HasFailed: false };

await test("the licenses load only when asked for, and once", async () => {
    const load = mock.fn(() => Promise.resolve(_notices));
    const licenses = NewLicenses(load);
    Assert.equal(load.mock.callCount(), 0);
    licenses.Load();
    licenses.Load();
    Assert.deepEqual(licenses.State.getState(), _notLoaded);
    await NextTurn();
    Assert.deepEqual(licenses.State.getState(), _loaded);
    licenses.Load();
    Assert.equal(load.mock.callCount(), 1);
});

await test("a failed load says so and logs why, and the next one can succeed", async () => {
    const load = mock.fn(() => Promise.resolve(_notices));
    load.mock.mockImplementationOnce(() => Promise.reject(new Error("planted")));
    const logged: string[] = [];
    const licenses = new LicensesCommands(load, { ReportError: text => logged.push(text) });
    licenses.Load();
    await NextTurn();
    Assert.deepEqual(licenses.State.getState(), { Text: null, HasFailed: true });
    Assert.equal(logged.length, 1);
    Assert.match(logged[0] ?? "", /^Error: planted/);
    licenses.Load();
    Assert.deepEqual(licenses.State.getState(), _notLoaded);
    await NextTurn();
    Assert.deepEqual(licenses.State.getState(), _loaded);
    Assert.equal(logged.length, 1);
});