import Assert from "node:assert/strict";
import { test } from "node:test";
import { LogProblem } from "./LogProblem.ts";

await test("a log with each expected entry once is right, in any order", () => {
    Assert.equal(LogProblem([["one"], ["two", "2"]], ["two is 2", "one"], true), null);
});

await test("an entry that nothing explains is named, also in a start that broke off", () => {
    Assert.match(LogProblem([], ["Error: late"], true) ?? "", /nothing explains:\nError: late/);
    Assert.match(LogProblem([["one"]], ["Error: late"], false) ?? "", /nothing explains:\nError: late/);
});

await test("a second entry of an expected error is one too many", () => {
    Assert.match(LogProblem([["one"]], ["one", "one"], true) ?? "", /nothing explains:\none/);
});

await test("a missing entry is named, unless the start broke off", () => {
    Assert.match(LogProblem([["one"]], [], true) ?? "", /did not log an entry with \["one"\]/);
    Assert.equal(LogProblem([["one"]], [], false), null);
});