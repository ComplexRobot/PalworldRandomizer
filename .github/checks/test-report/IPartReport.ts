import type { ICheckResult } from "./ICheckResult.ts";

/** What one job did for its part of the tests. */
export interface IPartReport {
    /** The name of the part with the place where it ran, such as Interface in Firefox. */
    readonly Part: string;

    /** The checks of the part, also those that did not get a try. */
    readonly Checks: readonly ICheckResult[];

    /** How many pages or apps the part started for the first tries. Those for a later try do not count. */
    readonly Starts: number;

    /** The most of these starts that the part may need. */
    readonly StartLimit: number;

    /** How often the part repeated input to a dialog or a window drag of the system. */
    readonly RepeatedInputs: number;

    /** What else the summary has to say, such as which check repeated an input. It fails nothing. */
    readonly Notes?: readonly string[];
}