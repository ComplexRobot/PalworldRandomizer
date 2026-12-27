import Assert from "node:assert/strict";
import { test } from "node:test";
import { DotNetStart } from "../Browser/DotNetStart.ts";
import type { DotNetStartState } from "../UI/Host/DotNetStartState.js";

await test("a watcher gets the present state and each change until it ends, and only the first failure counts", () => {
    const start = new DotNetStart();
    const states: DotNetStartState[] = [];
    const end = start.Watch(state => states.push(state));
    start.Fail("NoMemory");
    start.Fail("NotStarted");
    const failed: DotNetStartState = { Kind: "Failed", Reason: "NoMemory" };
    Assert.deepEqual(states, [{ Kind: "Starting" }, failed]);
    start.Watch(state => {
        Assert.deepEqual(state, failed);
    })();
    end();
    start.Run();
    Assert.equal(states.length, 2);
    start.Watch(state => states.push(state));
    Assert.deepEqual(states.at(-1), { Kind: "Running" });
});