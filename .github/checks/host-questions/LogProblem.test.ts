import Assert from "node:assert/strict";
import { test } from "node:test";
import type { ILogEntries } from "./ILogEntries.ts";
import { LogProblem } from "./LogProblem.ts";

/** The entries that the log has to hold and those that it may hold. */
function Known(expected: ILogEntries["Expected"], possible: ILogEntries["Possible"] = []): ILogEntries {
    return { Expected: expected, Possible: possible };
}

await test("a log with each expected entry once is right, in any order", () => {
    Assert.equal(LogProblem(Known([["one"], ["two", "2"]]), ["two is 2", "one"], true), null);
});

await test("an entry that nothing explains is named, also in a start that broke off", () => {
    Assert.match(LogProblem(Known([]), ["Error: late"], true) ?? "", /nothing explains:\nError: late/);
    Assert.match(LogProblem(Known([["one"]]), ["Error: late"], false) ?? "", /nothing explains:\nError: late/);
});

await test("a second entry of an expected error is one too many", () => {
    Assert.match(LogProblem(Known([["one"]]), ["one", "one"], true) ?? "", /nothing explains:\none/);
});

await test("a missing entry is named, unless the start broke off", () => {
    Assert.match(LogProblem(Known([["one"]]), [], true) ?? "", /did not log an entry with \["one"\]/);
    Assert.equal(LogProblem(Known([["one"]]), [], false), null);
});

await test("a possible entry may be missing and may come once", () => {
    const known = Known([["one"]], [["held"]]);
    Assert.equal(LogProblem(known, ["one"], true), null);
    Assert.equal(LogProblem(known, ["held", "one"], true), null);
    Assert.match(LogProblem(known, ["held", "one", "held"], true) ?? "", /nothing explains:\nheld/);
});