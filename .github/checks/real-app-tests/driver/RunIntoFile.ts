import { spawn } from "node:child_process";
import { closeSync, openSync, rmSync, statSync } from "node:fs";
import type { ICommand } from "./ICommand.ts";

/**
 * Runs the command in the folder, with what it writes in the file, which goes when it writes nothing. Fails when it
 * ends with an error, and when it still runs at the signal, which ends it. A program of root runs on then, and the
 * driver can end without waiting for it.
 */
export function RunIntoFile({ Program: program, Arguments: given, Environment: environment }: ICommand, folder: string,
    file: string, signal: AbortSignal): Promise<void> {
    const output = openSync(file, "w");

    try {
        const { promise, resolve, reject } = Promise.withResolvers<undefined>();
        const running = spawn(program, given, { cwd: folder, env: environment ?? process.env, signal,
            killSignal: "SIGKILL", stdio: ["ignore", output, output], windowsHide: true });
        running.on("error", reject);
        running.once("exit", (code, end) => {
            if (statSync(file).size === 0) {
                rmSync(file);
            }

            if (code === 0) {
                resolve(undefined);
            } else {
                reject(new Error(`${program} ended with ${String(code ?? end)}`));
            }
        });
        running.unref();
        return promise;
    } finally {
        closeSync(output);
    }
}