import type { ICheckResult } from "../../test-report/ICheckResult.ts";

/** Runs the checks of a part on an open machine. Its results can be read before its end. */
export interface IPartRunner<Check> {
    /** The tries of each check so far. */
    readonly Results: readonly ICheckResult[];

    /** How often the first tries started the app or loaded its page. */
    readonly StartCount: number;

    /** The check of each input that the system lost and that went out again, and why. */
    readonly RepeatedInputs: readonly string[];

    /** Runs the checks until each one passed or has no try left. */
    Run(checks: readonly Check[]): Promise<void>;

    /** Starts no other try from now on. */
    Stop(): void;
}