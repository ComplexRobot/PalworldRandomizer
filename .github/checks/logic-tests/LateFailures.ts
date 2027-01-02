// The test files of TestProcess.test.ts, in place of the bundle with those of the app. The tests in them pass.
import { syncBuiltinESMExports } from "node:module";
import { test } from "node:test";
import timers from "node:timers";
import { MessageChannel as EndlessChannel } from "node:worker_threads";
import { gzipSync } from "node:zlib";
import { RunTestFiles } from "../../../PalworldRandomizer.DomRenderer/TestRunner/RunTestFiles.ts";

/** The milliseconds of a timer that comes only after the last test of a file. */
const _lateTime = 20_000;

/** The bytes in an archive whose unpacking goes on for a while after its test. */
const _archiveSize = 30_000_000;

/** The bytes that the archive lacks at its end. */
const _missingSize = 100;

/** Unpacks an archive that breaks off, and fails there. */
async function Unpack(): Promise<void> {
    const archive = gzipSync(new Uint8Array(_archiveSize)).subarray(0, -_missingSize);
    const unpacked = new Blob([archive]).stream().pipeThrough(new DecompressionStream("gzip"));
    await new Response(unpacked).arrayBuffer();
}

/** Leaves the work alone, so that nothing hears of its failure. */
function Leave(work: Promise<void>): void {
    Promise.withResolvers<unknown>().resolve(work);
}

/** Has the timer that StartTests.ts starts after the last file come at once, so that no test waits for it. */
function SkipLastTimer(): void {
    const { setTimeout: startTimer } = timers;
    Reflect.set(timers, "setTimeout", (call: () => void) => startTimer(call, 0));
    syncBuiltinESMExports();
}

/** A test file whose test starts the work and does not wait for it. */
function FileWith(start: () => void): () => Promise<void> {
    return async () => {
        await test("a test", start);
    };
}

/** The test files by their names. */
const _files: Readonly<Record<string, () => Promise<void>>> = {
    Good: FileWith(() => undefined),
    LateLog: FileWith(() => {
        setTimeout(() => {
            console.error("logged late");
        }, _lateTime);
    }),

    /** Runs two tests, of which the error belongs to the second, although the timer of the first one is due before. */
    async LateThrow() {
        await test("another test", () => {
            setTimeout(() => undefined, _lateTime);
        });
        await FileWith(() => {
            setTimeout(() => {
                throw new Error("thrown late");
            }, _lateTime);
        })();
    },

    LateRejection: FileWith(() => {
        setTimeout(() => {
            Leave(Promise.reject(new Error("rejected late")));
        }, _lateTime);
    }),
    ExitCode: FileWith(() => {
        process.exitCode = 3;
    }),
    Unended: FileWith(() => {
        new EndlessChannel().port1.on("message", () => undefined);
        SkipLastTimer();
        // StartTests.ts then tells that the process went on, which would look like a fault in the log of this job. The
        // end of the file resets each mock before that.
        Reflect.set(process.stderr, "write", () => true);
    }),
    WrongMessage: FileWith(() => {
        process.send?.({ Kind: "TestEnded" });
    }),
    LateUnpacking: FileWith(() => {
        Leave(Unpack());
    }),
    LateLogOfUnpacking: FileWith(() => {
        Unpack().catch(() => {
            console.error("not unpacked");
        });
    }),
};

/** Runs the test files that the messages name. */
export async function RunAll(messages: AsyncIterable<unknown[]>): Promise<void> {
    await RunTestFiles(_files, messages);
}