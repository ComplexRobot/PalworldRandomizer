import { execFileSync } from "node:child_process";

/** The milliseconds that a command has. */
export const CommandLimit = 10_000;

/** The milliseconds that a command has which writes or bundles the files of the questions. */
export const PreparationLimit = 60_000;

/**
 * Runs the command and gives what it writes. Fails for an error code, and for a command that does not end in time,
 * which it kills. Node does nothing else meanwhile, so no limit of a start can end a stuck command.
 */
export function OutputOf(program: string, given: readonly string[]): string {
    return execFileSync(program, given, {
        encoding: "utf8", timeout: CommandLimit, killSignal: "SIGKILL", stdio: ["ignore", "pipe", "pipe"],
    });
}