import Assert from "node:assert/strict";
import Path from "node:path";
import { test } from "node:test";
import { EmptyQueue } from "../../../PalworldRandomizer.DomRenderer/TestRunner/EmptyQueue.ts";
import type { IProcessEnd } from "../../../PalworldRandomizer.DomRenderer/TestRunner/IProcessEnd.ts";
import { TestProcess } from "../../../PalworldRandomizer.DomRenderer/TestRunner/TestProcess.ts";

/** The module with the test files. */
const _files = Path.join(import.meta.dirname, "ProcessTestFiles.ts");

/** How each test file failed beside its tests, and how the process ended after the last one. */
interface IRun {
    /** Why each file failed, or null, in their order. */
    readonly Failures: readonly (string | null)[];

    /** The end of the process. */
    readonly End: IProcessEnd;
}

/** Starts a process for the test files. */
function StartProcess(): TestProcess {
    // Node.js reports the tests of this process in a form of its own, and a process below it would do so too.
    Reflect.deleteProperty(process.env, "NODE_TEST_CONTEXT");
    return new TestProcess();
}

/** Has a process run the test files with the names. Their tests have to pass. */
async function Run(...files: readonly string[]): Promise<IRun> {
    const runner = StartProcess();
    runner.Load(_files);
    const failures: (string | null)[] = [];

    try {
        for (const file of files) {
            const { Failure: failure, Results: results } = await runner.Run(file);
            Assert.ok(results.every(({ Failure: reason }) => reason === null));
            failures.push(failure);
        }
    } catch (error) {
        await runner.End();
        throw error;
    }

    return { Failures: failures, End: await runner.End() };
}

await test("a file whose work is done with its test passes", async () => {
    Assert.deepEqual(await Run("Good"), { Failures: [null], End: { Failure: null, LateErrors: new Map() } });
});

await test("an error that is logged after the last test fails the file", async () => {
    const { Failures: [failure] } = await Run("LateLog");
    Assert.match(failure ?? "", /logged late/);
});

await test("an exit code that a test leaves fails the file", async () => {
    const { Failures: [failure] } = await Run("ExitCode");
    Assert.match(failure ?? "", /left the exit code 3/);
});

await Promise.all(([
    ["LateThrow", /Test "a test".+"Error: thrown late"/], ["LateRejection", /Test "a test".+"Error: rejected late"/],
    ["LateUnpacking", /Test "a test".+"TypeError/], ["LateLogOfUnpacking", /not unpacked/],
] as const).map(([name, reason]) => test(`${name} fails its own file, as the last one and before another`, async () => {
    const { End: last } = await Run("Good", name);
    const { End: early } = await Run(name, "Good");
    [last, early].forEach(end => {
        Assert.equal(end.Failure, null);
        Assert.deepEqual([...end.LateErrors.keys()], [name]);
        Assert.match(end.LateErrors.get(name) ?? "", reason);
    });
})));

await test("an unpacking that fails late fails its file among the results, and not the file after it", async () => {
    const [unpacking, good] = await EmptyQueue(["LateUnpacking", "Good"], StartProcess(), _files);
    Assert.match(unpacking?.Failure ?? "", /Test "a test".+"TypeError/);
    Assert.deepEqual(good, { File: "Good", Failure: null, Results: [{ Name: "a test", Failure: null }] });
});

await test("a process that goes on after its last file ends at its limit and fails", async () => {
    const { End: end } = await Run("Unended");
    Assert.match(end.Failure ?? "", /after the last test of the file, with 2,/);
});

await test("a message of a wrong form ends the run", async () => {
    await Assert.rejects(Run("WrongMessage"), /has the form of no message/);
});