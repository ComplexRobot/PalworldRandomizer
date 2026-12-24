import Assert from "node:assert/strict";
import { test } from "node:test";
import { LacksFittingDotNet } from "./LauncherExit.ts";

/** Whether the exit code tells of a .NET that does not fit. */
function BlamesDotNet(code: number): boolean {
    return LacksFittingDotNet({ code, signal: null });
}

await test("a launcher that finds or loads no .NET is told on each system", () => {
    [
        0x80008082, 0x80008083, 0x80008084, 0x80008087, 0x80008088, 0x80008089, 0x8000808B, 0x8000808C, 0x8000808E,
        0x80008093, 0x80008096,
    ].forEach(code => {
        Assert.equal(BlamesDotNet(code | 0), true, code.toString(16));
        Assert.equal(BlamesDotNet(code & 0xFF), true, code.toString(16));
    });
});

await test("an end of the program itself does not blame .NET", () => {
    [0, 1, 0x80008081, 0x8000809F, 0xE0434352, 0xC0000005, 0xC0000089, 0x80131687].forEach(code => {
        Assert.equal(BlamesDotNet(code | 0), false, code.toString(16));
    });
    Assert.equal(LacksFittingDotNet({ code: null, signal: 6 }), false);
});