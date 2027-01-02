import Assert from "node:assert/strict";
import fs from "node:fs";
import { syncBuiltinESMExports } from "node:module";
import { mock, test } from "node:test";
import type { ICheckResult } from "../test-report/ICheckResult.ts";
import { RetryFailed } from "./RetryFailed.ts";

/** What RetryFailed gives. Keeps the failures from the log of this job, in which they would look like real ones. */
function Retried(...given: Parameters<typeof RetryFailed>): readonly ICheckResult[] {
    const write = mock.method(fs, "writeSync", (...[, text]: readonly [number, Uint8Array]) => text.length);
    syncBuiltinESMExports();

    try {
        return RetryFailed(...given);
    } finally {
        write.mock.restore();
        syncBuiltinESMExports();
    }
}

await test("only a failed check runs again, until it passes and at most three times in all", () => {
    const later = new Map([["Rare", ["second", null]], ["Broken", ["second", "third", "fourth"]]]);
    const first = new Map([["Good", null], ["Rare", "first"], ["Broken", "first"]]);
    Assert.deepEqual(Retried(first, name => later.get(name)?.shift() ?? null), [
        { Name: "Good", Tries: [null] },
        { Name: "Rare", Tries: ["first", "second", null] },
        { Name: "Broken", Tries: ["first", "second", "third"] },
    ]);
});

await test("the log has the failure of each check before the first one runs again", () => {
    const log: string[] = [];
    RetryFailed(new Map([["Good", null], ["First", "one"], ["Second", "two"]]), name => {
        log.push(name);
        return null;
    }, text => {
        log.push(text);
    });
    Assert.deepEqual(log,
        ["Failed on the first try: First\none\n", "Failed on the first try: Second\ntwo\n", "First", "Second"]);
});

await test("a try without a result is a failure", () => {
    Assert.deepEqual(Retried(new Map([["Lost", "first"]]), () => undefined).map(({ Tries: tries }) => tries.at(-1)),
        ["The check has no result, so it did not run."]);
});

await test("no check runs again when over 20 failed, because they then have one cause", () => {
    const first = new Map(Array.from(Array(21).keys(), index => [String(index), "first"]));
    const checks = RetryFailed(first, () => null);
    Assert.ok(checks.every(({ Tries: tries }) => tries.length === 1));
});