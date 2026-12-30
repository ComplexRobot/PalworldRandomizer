import { rmSync } from "node:fs";

/** The most tries to remove a file that a program which ended just now still holds. */
const _tries = 50;

/** The milliseconds by which each pause between two tries is longer than the one before. */
const _pause = 20;

/** Removes the file or the folder with everything in it, if it is there. Waits for a program that still holds it. */
export function RemoveFolder(path: string): void {
    rmSync(path, { recursive: true, force: true, maxRetries: _tries, retryDelay: _pause });
}