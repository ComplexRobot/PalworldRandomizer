import { RunTool } from "../real-app-tests/driver/RunTool.ts";

/** The milliseconds that a command has. */
export const CommandLimit = 10_000;

/**
 * Runs the command and gives what it writes. Fails for an error code, and for a command that does not end in time,
 * which it kills. Node does nothing else meanwhile, so no limit of a start can end a stuck command.
 */
export function OutputOf(program: string, given: readonly string[]): string {
    const { Code: code, Output: output, Errors: errors } = RunTool(program, given, CommandLimit);

    if (code !== 0) {
        throw new Error(`${program} ${given.join(" ")}: ended with ${String(code)}\n${errors}`);
    }

    return output;
}