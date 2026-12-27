import Assert from "node:assert/strict";
import { test } from "node:test";
import { BrowserErrorLog } from "../Browser/BrowserErrorLog.ts";
import { StartFailureOf, TakeDotNetErrors } from "../Browser/DotNetErrors.ts";
import { ErrorLogKey } from "../Renderer/ErrorLogKey.ts";
import type { DotNetStartFailure } from "../UI/Host/DotNetStartFailure.js";
import { NewWindow } from "./NewWindow.ts";

/** The address of a page that has a storage. */
const _address = "https://example.com/";

/** The address of a script of .NET in the page. */
const _script = `${_address}_framework/dotnet.js`;

/** The messages with which .NET and the browsers end a start, with the reason that each tells. */
const _messages: readonly (readonly [string, DotNetStartFailure])[] = [
    [`download '${_address}a.wasm' for a.wasm failed 404 Not Found`, "NotLoaded"],
    ["Failed to load resource 'a.wasm': empty response", "NotLoaded"],
    [`Failed to fetch dynamically imported module: ${_script}`, "NotLoaded"],
    [`error loading dynamically imported module: ${_script}`, "NotLoaded"],
    ["Importing a module script failed.", "NotLoaded"],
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

await test("only errors of .NET go to the log and to no other listener, until the taking ends", () => {
    const page = NewWindow(_address);
    const shown: string[] = [];
    ["error", "unhandledrejection"].forEach(name => {
        page.addEventListener(name, () => shown.push(name));
    });

    /** Has the page meet an error and a rejection from the script, and gives the names of those that it showed. */
    function MeetErrors(address: string): readonly string[] {
        const error = ErrorFrom(address);
        const rejection: Partial<PromiseRejectionEvent> = { reason: error };
        shown.length = 0;
        page.dispatchEvent(new page.ErrorEvent("error", { error, message: "" }));
        page.dispatchEvent(new page.ErrorEvent("error", { filename: address, message: "planted" }));
        page.dispatchEvent(Object.assign(new page.Event("unhandledrejection"), rejection));
        return [...shown];
    }

    const all = ["error", "error", "unhandledrejection"];
    const end = TakeDotNetErrors(page, new BrowserErrorLog(page));
    Assert.deepEqual(MeetErrors(`${_address}Host.js`), all);
    Assert.equal(page.localStorage.getItem(ErrorLogKey), null);
    Assert.deepEqual(MeetErrors(_script), []);
    const log = page.localStorage.getItem(ErrorLogKey);
    Assert.equal(log?.match(/planted/g)?.length, all.length);
    end();
    Assert.deepEqual(MeetErrors(_script), all);
    Assert.equal(page.localStorage.getItem(ErrorLogKey), log);
});