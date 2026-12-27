import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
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

/**
 * Starts the program with the .NET in a host that tells the page the events of its process at once. Hands takeState
 * each state of a request, and write each text that the page writes to the process, for which it gives the answer.
 */
function Start(dotNet: IDotNetCandidate, events: readonly ProcessEvent[], logError: (error: unknown) => void,
    takeState: (line: string) => void = Assert.fail,
    write: (text: string) => unknown = Assert.fail): Promise<IAppProgram> {
    // The app's page has a window and a storage, which Node.js lacks.
    Object.defineProperty(globalThis, "window", { value: globalThis });
    const { sessionStorage: storage } = NewWindow("https://localhost");
    Object.defineProperty(globalThis, "sessionStorage", { value: storage, configurable: true });
    mockIPC((command, options) => {
        if (command === "plugin:shell|stdin_write") {
            return write(String(Reflect.get(options ?? {}, "buffer")));
        }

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
    return StartProgram(dotNet, logError, () => undefined, takeState);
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

await test("a line with a state goes on as it is, and every other line is logged", async () => {
    const errors = CollectErrors();
    const states: string[] = [];
    const output = "{\"Kind\":\"Ready\"}\n{\"Kind\":\"Testing\"}\nThe file stays.\r\n{\"Kind\":\"Refused\"}\r\n{\"Kin";
    await Start(_own, [["Stdout", Bytes(output)]], errors.Log, line => {
        states.push(line);
    });
    Assert.deepEqual(states, ["{\"Kind\":\"Testing\"}", "{\"Kind\":\"Refused\"}"]);
    Assert.deepEqual(errors.Texts, ["The file stays."]);
});

await test("lines reach the process one after the other, and only the end of the process is no error", async () => {
    const written: string[] = [];
    const first = Promise.withResolvers<null>();
    const ends = [32, 109, 232].map(number => () => Promise.reject(new Error(`planted (os error ${String(number)})`)));
    const answers = [
        () => first.promise,
        ...ends,
        () => Promise.reject(new Error("planted")),
        () => Promise.resolve(null),
    ];
    const program = await Start(_own, [["Stdout", Bytes("Ready\n")]], Assert.ifError, Assert.fail, text => {
        written.push(text);
        return answers.shift()?.();
    });
    const lines = ["ü", "ended 1", "ended 2", "ended 3", "failed", "last"];
    const writing = Promise.allSettled(lines.map(line => program.Write(line)));
    await NextTurn();
    Assert.equal(written.length, 1);
    first.resolve(null);
    const results = await writing;
    Assert.deepEqual(results.map(({ status }) => status === "rejected"), lines.map(line => line === "failed"));
    Assert.deepEqual(written, lines.map(line => `${line}\n`));
});