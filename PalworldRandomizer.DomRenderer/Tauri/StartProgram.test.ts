import Assert from "node:assert/strict";
import { test } from "node:test";
import { Channel } from "@tauri-apps/api/core";
import { mockIPC } from "@tauri-apps/api/mocks";
import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { CollectErrors } from "../RendererTests/CollectErrors.ts";
import { NewWindow } from "../RendererTests/NewWindow.ts";
import type { IAppProgram } from "./IAppProgram.js";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";
import { StartProgram } from "./StartProgram.ts";
import { UnfitDotNetError } from "./UnfitDotNetError.ts";

/**
 * What the plugin tells the page about a process: the name of the event, and the bytes that the process wrote or how it
 * ended.
 */
type ProcessEvent = readonly ["Stdout" | "Stderr", readonly number[]]
    | readonly ["Terminated", Readonly<TerminatedPayload>];

/** The .NET that the launcher finds by itself. */
const _system: IDotNetCandidate = { Installed: null, Unneeded: [] };

/** A .NET that the app installed. */
const _own: IDotNetCandidate = {
    Installed: { Folder: "own", Path: "/data/own", Mark: "/data/own/mark", Version: "11.0.2" },
    Unneeded: [],
};

/** The events of a process whose launcher cannot use the .NET and says so. */
const _refusal: readonly ProcessEvent[] = [
    ["Stderr", Bytes("Failed to load libhostfxr.so, planted\n")],
    ["Terminated", { code: 0x82, signal: null }],
];

/** The bytes of the text. */
function Bytes(text: string): readonly number[] {
    return [...new TextEncoder().encode(text)];
}

/** Starts the program with the .NET in a host that tells the page the events of its process at once. */
function Start(dotNet: IDotNetCandidate, events: readonly ProcessEvent[],
    logError: (error: unknown) => void): Promise<IAppProgram> {
    // The app's page has a window and a storage, which Node.js lacks.
    Object.defineProperty(globalThis, "window", { value: globalThis });
    const { sessionStorage: storage } = NewWindow("https://localhost");
    Object.defineProperty(globalThis, "sessionStorage", { value: storage, configurable: true });
    mockIPC((command, options) => {
        if (command !== "plugin:shell|spawn") {
            return null;
        }

        const channel: unknown = Reflect.get(options ?? {}, "onEvent");
        Assert.ok(channel instanceof Channel);
        events.forEach(([name, payload]) => {
            channel.onmessage(Object.fromEntries([["event", name], ["payload", payload]]));
        });
        return 1;
    });
    return StartProgram(dotNet, logError, () => undefined);
}

await test("a .NET of the app that the launcher refuses is logged with the text of the launcher", async () => {
    const errors = CollectErrors();
    await Assert.rejects(Start(_own, _refusal, errors.Log), UnfitDotNetError);
    Assert.deepEqual(errors.Texts, ["The .NET program of the app ended with the exit code 130.\n"
        + "Failed to load libhostfxr.so, planted"]);
});

await test("a computer without .NET is no error", async () => {
    await Assert.rejects(Start(_system, _refusal, Assert.ifError), UnfitDotNetError);
});

await test("each line of the program after the first one is logged, also when its bytes come apart", async () => {
    const errors = CollectErrors();
    const output = Bytes("Ready\r\nThe file “a” stays.\r\nThe file “b” stays.\n");
    const middle = Bytes("Ready\r\nThe file “").length - 1;
    const events: readonly ProcessEvent[] = [["Stdout", output.slice(0, middle)], ["Stdout", output.slice(middle)]];
    const program = await Start(_own, events, errors.Log);
    Assert.equal(program.HasAnswered, true);
    Assert.deepEqual(errors.Texts, ["The file “a” stays.", "The file “b” stays."]);
});