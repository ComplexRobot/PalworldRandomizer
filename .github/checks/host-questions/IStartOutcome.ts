import type { IAnswerPair } from "./IAnswerPair.ts";

/** What one start of the app brought. */
export interface IStartOutcome {
    /** The answers of both hosts, as far as they came. */
    readonly Pairs: readonly IAnswerPair[];

    /** The kinds of the answers of the real host, or none when the start broke off. */
    readonly Kinds: readonly string[];

    /** Why the start has not all answers, with the first question that it did not get to, or null when it has them. */
    readonly Broken: string | null;

    /** What went wrong after the answers or beside them, such as an app that ended with an error code. */
    readonly Late: readonly string[];

    /** The entries of the error log after the end, without their times. */
    readonly Entries: readonly string[];

    /** How many pages or apps this took. */
    readonly Starts: number;
}