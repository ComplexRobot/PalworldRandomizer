import Assert from "node:assert/strict";
import { test } from "node:test";
import type { FileInfo } from "@tauri-apps/plugin-fs";
import { DataFolder, PieceSize } from "./DataFolder.ts";
import { FullDiskError } from "./FullDiskError.ts";
import { AnswerCommands } from "./TestCommands.ts";

/** What the functions of Tauri can say of a full disk. */
const _fullDisk: readonly string[] = [
    "failed to write bytes to file at path: a with error: No space left on device (os error 28)",
    "Es ist zu wenig Speicherplatz (os error 112)", "(os error 28), planted",
];

/** Has the function of Tauri fail with the text, and each other one succeed. */
function FailIn(command: string, text: string): void {
    AnswerCommands(called => called === `plugin:fs|${command}` ? Promise.reject(new Error(text)) : null);
}

/** Data of more than two pieces, whose bytes differ from piece to piece. */
function LargeData(): Uint8Array {
    return Uint8Array.from({ length: 2 * PieceSize + 5 }, (...[, index]) => index % 251);
}

/** The bytes and their number behind them in eight bytes, as the plugin of Tauri answers a read. */
function ReadAnswer(bytes: Uint8Array): ArrayBuffer {
    const answer = new Uint8Array(bytes.length + 8);
    answer.set(bytes);
    new DataView(answer.buffer).setBigUint64(bytes.length, BigInt(bytes.length));
    return answer.buffer;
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

await test("a large file is written in pieces that together are the data, and an empty one in one piece", async () => {
    for (const [data, sizes] of [[LargeData(), [PieceSize, PieceSize, 5]], [new Uint8Array(), [0]]] as const) {
        const pieces: Uint8Array[] = [];
        AnswerCommands((called, piece) => {
            if (called === "plugin:fs|write_file" && piece instanceof Uint8Array) {
                pieces.push(piece);
            }
        });
        await new DataFolder().Write("a/b", data);
        Assert.deepEqual(pieces.map(piece => piece.byteLength), sizes);
        Assert.ok(Buffer.concat(pieces).equals(data));
    }
});

await test("a large file is read in pieces, also when a read gives less than it was asked for", async () => {
    const data = LargeData();
    const info: Pick<FileInfo, "size" | "mtime"> = { size: data.byteLength, mtime: null };

    for (const most of [PieceSize, 1_000_000]) {
        const calls: string[] = [];
        let start = 0;
        AnswerCommands(called => {
            calls.push(called);

            if (called !== "plugin:fs|read") {
                return called === "plugin:fs|stat" ? info : null;
            }

            const piece = data.subarray(start, start + most);
            start += piece.byteLength;
            return ReadAnswer(piece);
        });
        Assert.ok(Buffer.from(await new DataFolder().Read("a/b")).equals(data));
        Assert.equal(calls.at(-1), "plugin:resources|close");
        Assert.equal(calls.filter(called => called === "plugin:fs|read").length, Math.ceil(data.byteLength / most));
    }
});