import Assert from "node:assert/strict";
import { test } from "node:test";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { UnreadableError } from "./UnreadableError.ts";

/** An error with the message and the stack. */
function ErrorWithStack(message: string, stack: string): Error {
    const error = new Error(message);
    error.stack = stack;
    return error;
}

await test("the stack of an error follows its text, which a stack that starts with it does not repeat", () => {
    Assert.equal(ErrorText(ErrorWithStack("planted", "Run@app://localhost/Host.js:1:2")),
        "Error: planted\nRun@app://localhost/Host.js:1:2");
    Assert.equal(ErrorText(ErrorWithStack("planted", "Error: planted\n    at Run (Host.js:1:2)")),
        "Error: planted\n    at Run (Host.js:1:2)");
});

await test("an error with an empty stack goes as its text", () => {
    Assert.equal(ErrorText(ErrorWithStack("planted", "")), "Error: planted");
});

await test("the error of a stack that cannot be read follows the text of the error", () => {
    const refusal = ErrorWithStack("refused", "Error: refused\n    at Read (dotnet.js:1:2)");
    Assert.equal(ErrorText(UnreadableError("planted", refusal)),
        "Error: planted\nIts stack cannot be read: Error: refused\n    at Read (dotnet.js:1:2)");
});

await test("a thrown value that is no error goes as its text", () => {
    Assert.equal(ErrorText("planted"), "planted");
});