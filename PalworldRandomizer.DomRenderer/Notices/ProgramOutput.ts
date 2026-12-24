import { execFileSync } from "node:child_process";

/** The most bytes that a program may print. */
const _mostOutput = 256 * 1024 * 1024;

/** What the program prints when it runs in the folder. */
export function OutputOf(program: string, folder: string, options: readonly string[]): string {
    return execFileSync(program, options, { cwd: folder, encoding: "utf8", maxBuffer: _mostOutput });
}