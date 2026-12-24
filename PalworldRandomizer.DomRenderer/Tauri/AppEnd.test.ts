import Assert from "node:assert/strict";
import { test } from "node:test";
import { EndText } from "./AppEnd.ts";

await test("the text for the error log tells the exit code and holds the whole crash", () => {
    const crash = "Unhandled exception. System.TypeLoadException: planted\r\n   at Program.Main()\r\n";
    Assert.equal(EndText({ code: 134, signal: null }, crash), "The .NET program of the app ended with the exit code "
    + "134.\nUnhandled exception. System.TypeLoadException: planted\r\n   at Program.Main()");
});

await test("the text for the error log tells the signal that ended the process", () => {
    Assert.equal(EndText({ code: null, signal: 9 }, ""), "The .NET program of the app ended with the exit code 9.");
});