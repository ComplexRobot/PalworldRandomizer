import { rmSync } from "node:fs";
import { HasCode, HeldCodes } from "../real-app-tests/driver/HasCode.ts";

/** The most looks at a folder that a program which ended just now still uses. */
const _mostLooks = 400;

/** The milliseconds between two looks. */
const _pause = 50;

/**
 * Removes the file or the folder with everything in it, if it is there. Waits only after an error that a file in use
 * can cause, although a plain refusal of the system can have the same code. Each look lists the folder anew, which the
 * own retries of rmSync do not do.
 */
export function RemoveFolder(path: string): void {
    const sleeper = new Int32Array(new SharedArrayBuffer(Int32Array.BYTES_PER_ELEMENT));

    for (let looks = 1; ; looks++) {
        try {
            rmSync(path, { recursive: true, force: true });
            return;
        } catch (error: unknown) {
            if (looks === _mostLooks || !HasCode(error, ...HeldCodes)) {
                throw error;
            }
        }

        Atomics.wait(sleeper, 0, 0, _pause);
    }
}