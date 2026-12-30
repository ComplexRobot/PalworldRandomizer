import { rmSync } from "node:fs";

/** The most looks at a folder that a program which ended just now still uses. */
const _mostLooks = 400;

/** The milliseconds between two looks. */
const _pause = 50;

/**
 * Removes the file or the folder with everything in it, if it is there. Waits for a program that still holds or writes
 * a file in it. Each look lists the folder anew, which the own retries of rmSync do not do.
 */
export function RemoveFolder(path: string): void {
    const sleeper = new Int32Array(new SharedArrayBuffer(Int32Array.BYTES_PER_ELEMENT));

    for (let looks = 1; ; looks++) {
        try {
            rmSync(path, { recursive: true, force: true });
            return;
        } catch (error: unknown) {
            if (looks === _mostLooks) {
                throw error;
            }
        }

        Atomics.wait(sleeper, 0, 0, _pause);
    }
}