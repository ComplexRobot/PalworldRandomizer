import Assert from "node:assert/strict";
import { test } from "node:test";
import { ReadFileResults } from "./ReadFileResults.ts";

await test("each test and each file has its failure, and tests of one name fail when any of them does", () => {
    const passed = { Name: "same", Failure: null };
    const results = [
        { File: "A.test.ts", Failure: null, Results: [passed, { Name: "same", Failure: "why" }, passed] },
        { File: "B.test.ts", Failure: "crash", Results: [passed] },
    ];
    Assert.deepEqual(ReadFileResults(JSON.stringify(results), ": "), {
        Tests: new Map([["A.test.ts: same", "why"], ["B.test.ts: same", null]]),
        Files: new Map([["A.test.ts", null], ["B.test.ts", "crash"]]),
    });
});

await test("a result of a wrong form is an error", () => {
    const file = { File: "A.test.ts", Failure: null, Results: [] };
    const results: readonly unknown[] = [
        file, [{ ...file, File: 1 }], [{ ...file, Failure: 1 }], [{ ...file, Results: null }],
        [{ ...file, Results: [{ Name: "a" }] }], [{ ...file, Results: [{ Failure: null }] }],
    ];
    results.forEach(result => {
        Assert.throws(() => ReadFileResults(JSON.stringify(result), ": "), /wrote no list of test files/);
    });
});