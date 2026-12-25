import Assert from "node:assert/strict";
import { test } from "node:test";
import { mockIPC } from "@tauri-apps/api/mocks";
import { DataFolder } from "./DataFolder.ts";
import { FullDiskError } from "./FullDiskError.ts";

/** What the functions of Tauri can say of a full disk. */
const _fullDisk: readonly string[] = [
    "failed to write bytes to file at path: a with error: No space left on device (os error 28)",
    "Es ist zu wenig Speicherplatz (os error 112)", "(os error 28), planted",
];

/** Has the function of Tauri fail with the text, and each other one succeed. */
function FailIn(command: string, text: string): void {
    // Tauri looks for its functions in the window of the page, which Node.js lacks.
    Object.defineProperty(globalThis, "window", { value: globalThis });
    mockIPC(called => called === `plugin:fs|${command}` ? Promise.reject(new Error(text)) : null);
}

/** Writes a file into a folder. */
function WriteFile(): Promise<void> {
    return new DataFolder().Write("a/b", new Uint8Array(1));
}

await test("a full disk is told as such on each system, in each step of a write and in any words", async () => {
    for (const step of ["mkdir", "write_file"]) {
        for (const text of _fullDisk) {
            FailIn(step, text);
            await Assert.rejects(WriteFile(), (error: unknown) =>
                error instanceof FullDiskError && error.message.includes(text));
        }
    }
});

await test("another error of a write is told as it is", async () => {
    for (const text of ["Permission denied (os error 13)", "os error 28", "planted"]) {
        FailIn("write_file", text);
        await Assert.rejects(WriteFile(), { name: "Error", message: text });
    }
});

await test("a rename waits for a program that holds the file, until the new path exists", async context => {
    context.mock.method(globalThis, "setTimeout", queueMicrotask);

    for (const [lastError, isPresent, tries] of [[null, false, 3], [2, false, 3], [32, true, 1]] as const) {
        const errors = [32, 5, lastError];
        FailIn("rename", "");
        mockIPC(command => {
            const error = command === "plugin:fs|rename" ? errors.shift() : null;
            return typeof error === "number" ? Promise.reject(new Error(`(os error ${String(error)})`)) : isPresent;
        });
        const move = new DataFolder().Move("a/b.new", "a/b");
        await (lastError === null ? move : Assert.rejects(move, /os error/));
        Assert.equal(errors.length, 3 - tries);
    }
});

await test("a program stays open from its first piece to its last, and no piece makes it again", async () => {
    const calls: string[] = [];
    FailIn("", "");
    const tauri: unknown = Reflect.get(globalThis, "__TAURI_INTERNALS__");
    Assert.ok(tauri instanceof Object);
    Reflect.set(tauri, "invoke", (...call: readonly unknown[]) => Promise.resolve(calls.push(JSON.stringify(call))));
    await new DataFolder().WriteProgram("a/b", ["c", "d"].map(text => () => Promise.resolve(new Response(text))));
    Assert.match(calls.join("\n"), /\|open.+\n(?:.+write_file.+create\W+false.+\n){2}.+resources\|close.+$/);
});