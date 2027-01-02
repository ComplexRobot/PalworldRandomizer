import { spawnSync } from "node:child_process";
import { Limits } from "./Limits.ts";

/**
 * Runs the program of the name until it ends, and gives its exit code and what it wrote. Fails when it takes longer
 * than the milliseconds. Nothing else of the tests runs meanwhile, not even the clock of their deadline.
 */
export function RunTool(name: string, given: readonly string[],
    limit: number = Limits.Step): Readonly<{ Code: number | null; Output: string; Errors: string }> {
    const { error, status: code, stdout: output, stderr: errors } = spawnSync(name, given,
        { encoding: "utf8", timeout: limit, killSignal: "SIGKILL" });

    if (error !== undefined) {
        throw new Error(`${name} ${given.join(" ")}: no end within ${String(limit)} ms, or no start: ${error.message}`,
            { cause: error });
    }

    return { Code: code, Output: output, Errors: errors };
}