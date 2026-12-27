import Assert from "node:assert/strict";
import { test } from "node:test";
import { StartFailureOf, TakeDotNetErrors } from "../Browser/DotNetErrors.ts";
import type { DotNetStartFailure } from "../UI/Host/DotNetStartFailure.js";
import { NewWindow } from "./NewWindow.ts";
import { UnreadableError } from "./UnreadableError.ts";

/** The address of a page. */
const _address = "https://example.com/";

/** The address of a script of .NET in the page. */
const _script = `${_address}_framework/dotnet.js`;

/** The start of the message of .NET about a file that did not load. */
const _failedDownload = `download '${_address}a.wasm' for a.wasm failed`;

/** The messages with which .NET and the browsers end a start, with the reason that each tells. */
const _messages: readonly (readonly [string, DotNetStartFailure])[] = [
    [`${_failedDownload} 404 Not Found`, "NotLoaded"],
    [`${_failedDownload} 0 TypeError: Failed to fetch`, "NotLoaded"],
    [`${_failedDownload} 0 TypeError: FetchEvent.respondWith received an error: TypeError: Load failed`, "NotLoaded"],
    ["Failed to load resource 'a.wasm': empty response", "NotLoaded"],
    [`Failed to fetch dynamically imported module: ${_script}`, "NotLoaded"],
    [`error loading dynamically imported module: ${_script}`, "NotLoaded"],
    ["Importing a module script failed.", "NotLoaded"],
    ["The operation was aborted. ", "NotLoaded"],
    ["WebAssembly.Memory(): could not allocate memory", "NoMemory"],
    [".NET runtime has failed to start, because too much memory was requested.", "NoMemory"],
    ["Out of memory", "NoMemory"],
    ["memory access out of bounds", "NotStarted"],
    ["planted", "NotStarted"],
];

/** An error that the script at the address threw. */
function ErrorFrom(address: string): Error {
    const error = new Error("planted");
    error.stack = `Error: planted\n    at Run (${address}:1:2)`;
    return error;
}

await test("the message of the error that ended the start tells the reason", () => {
    _messages.forEach(([message, reason]) => {
        Assert.equal(StartFailureOf(new Error(message)), reason, message);
    });
});

await test("a rejection of C#, whose stack .NET refuses, is taken as one of .NET", () => {
    const page = NewWindow(_address);
    const taken: unknown[] = [];
    TakeDotNetErrors(page, error => taken.push(error));
    const rejection: Partial<PromiseRejectionEvent> = { reason: UnreadableError("planted", ErrorFrom(_script)) };
    page.dispatchEvent(Object.assign(new page.Event("unhandledrejection"), rejection));
    Assert.deepEqual(taken.map(String), ["Error: planted"]);
});

await test("only errors of .NET are taken from the listeners that the page adds later, until the taking ends", () => {
    const page = NewWindow(_address);
    const taken: unknown[] = [];
    const shown: string[] = [];
    const end = TakeDotNetErrors(page, error => taken.push(error));
    ["error", "unhandledrejection"].forEach(name => {
        page.addEventListener(name, () => shown.push(name));
    });

    /** Has the page meet two errors and a rejection from the script, and tells which it showed and how many it took. */
    function MeetErrors(address: string): readonly [readonly string[], number] {
        const error = ErrorFrom(address);
        const rejection: Partial<PromiseRejectionEvent> = { reason: error };
        taken.length = 0;
        shown.length = 0;
        page.dispatchEvent(new page.ErrorEvent("error", { error, message: "" }));
        page.dispatchEvent(new page.ErrorEvent("error", { filename: address, message: "planted" }));
        page.dispatchEvent(Object.assign(new page.Event("unhandledrejection"), rejection));
        return [[...shown], taken.length];
    }

    const all = ["error", "error", "unhandledrejection"];
    Assert.deepEqual(MeetErrors(`${_address}Host.js`), [all, 0]);
    Assert.deepEqual(MeetErrors(_script), [[], all.length]);
    Assert.equal(taken[1], "planted");
    end();
    Assert.deepEqual(MeetErrors(_script), [all, 0]);
});