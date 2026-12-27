import Assert from "node:assert/strict";
import { test } from "node:test";
import { DotNetStart } from "../Browser/DotNetStart.ts";
import type { DotNetStartState } from "../UI/Host/DotNetStartState.js";

await test("a watcher gets the present state and each change until it ends, and the first reason stays", () => {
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

await test("a better reason takes the place of the general one, and not of another", () => {
    const start = new DotNetStart();
    const states: DotNetStartState[] = [];
    start.Watch(state => states.push(state));
    start.Fail("NotStarted");
    start.Fail("NotStarted");
    start.Fail("NotLoaded");
    start.Fail("NoMemory");
    Assert.deepEqual(states.slice(1),
        [{ Kind: "Failed", Reason: "NotStarted" }, { Kind: "Failed", Reason: "NotLoaded" }]);
});