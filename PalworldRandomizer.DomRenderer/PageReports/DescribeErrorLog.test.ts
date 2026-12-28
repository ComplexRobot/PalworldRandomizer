import Assert from "node:assert/strict";
import { test } from "node:test";
import { DescribeErrorLog } from "./DescribeErrorLog.ts";

/** An entry of the log, with a stack. */
const _first = "2026-12-28 21:42:05Z\nError: first\n    at Host.js:1\n\n\n";

/** A later entry. */
const _second = "2026-12-28 21:42:06Z\nError: second\n\n\n";

/** The time of the load of the page and that of the start of the report script. */
const _times = [Date.UTC(2026, 11, 28, 21, 42, 5), Date.UTC(2026, 11, 28, 21, 42, 5, 250)] as const;

/** The line with these times. */
const _timesLine = "The page loaded at 2026-12-28T21:42:05.000Z, and its report script started at "
    + "2026-12-28T21:42:05.250Z.";

await test("the text tells the entries from before the start of the report script from the later ones", () => {
    Assert.equal(DescribeErrorLog(_first + _second, _first.length, ..._times), [
        _timesLine,
        "Entries of the error log from before the start of the report script: 1",
        "2026-12-28 21:42:05Z Error: first",
        "Entries of the error log from after the start of the report script: 1",
        "2026-12-28 21:42:06Z Error: second",
    ].join("\n"));
});

await test("the text says that an empty log holds no entry", () => {
    Assert.equal(DescribeErrorLog("", 0, ..._times), [
        _timesLine,
        "Entries of the error log from before the start of the report script: 0",
        "Entries of the error log from after the start of the report script: 0",
    ].join("\n"));
});

await test("the text names the newest 20 entries and the start of a long one", () => {
    const entries = Array.from(Array(30).keys(), number => `time\n${String(number)} ${"x".repeat(300)}\n\n\n`);
    const lines = DescribeErrorLog(entries.join(""), 0, ..._times).split("\n").slice(3);
    Assert.equal(lines.length, 20);
    Assert.match(lines[0] ?? "", /^time 10 x{197}$/);
    Assert.match(lines.at(-1) ?? "", /^time 29 x{197}$/);
});