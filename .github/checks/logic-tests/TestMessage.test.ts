import Assert from "node:assert/strict";
import { test } from "node:test";
import { IsTestMessage } from "../../../PalworldRandomizer.DomRenderer/TestRunner/TestMessage.ts";

await test("each kind of message has its form", () => {
    const messages: readonly unknown[] = [
        { Kind: "TestStarted", Name: "a" },
        { Kind: "TestEnded", Result: { Name: "a", Failure: "why" } },
        { Kind: "FileEnded", Failure: null },
        { Kind: "LateError", File: "a", Error: "Error", Failure: "why" },
        { Kind: "Diagnostic", Text: "a" },
    ];
    Assert.ok(messages.every(IsTestMessage));
});

await test("a message of a wrong form is none", () => {
    const messages: readonly unknown[] = [
        null, "FileEnded", {}, { Kind: "Other" }, { Kind: "TestStarted" }, { Kind: "TestStarted", Name: 1 },
        { Kind: "TestEnded", Failure: null }, { Kind: "TestEnded", Result: { Name: "a" } },
        { Kind: "TestEnded", Result: { Failure: null } }, { Kind: "FileEnded" }, { Kind: "FileEnded", Failure: 1 },
        { Kind: "LateError", File: "a", Error: "Error", Failure: null },
        { Kind: "LateError", File: "a", Failure: "why" }, { Kind: "LateError", Error: "Error", Failure: "why" },
        { Kind: "Diagnostic" },
    ];
    Assert.deepEqual(messages.filter(IsTestMessage), []);
});