import type { IAnswerPair } from "./IAnswerPair.ts";

/** What one start of the app brought. */
export interface IStartOutcome {
    /** The answers of both hosts, as far as they came. */
    readonly Pairs: readonly IAnswerPair[];

    /** The kinds of the answers of the real host, which the page tells with its last message, or none without that. */
    readonly Kinds: readonly string[];

    /**
     * Why the start broke off before the end of its questions, with the first one that it did not get to, or null when
     * it asked them all. A question without an answer does not break it off.
     */
    readonly Broken: string | null;

    /** What went wrong after the answers or beside them, such as an app that ended with an error code. */
    readonly Late: readonly string[];

    /** The entries of the error log after the end, without their times. */
    readonly Entries: readonly string[];

    /** How many pages or apps this took. */
    readonly Starts: number;
}