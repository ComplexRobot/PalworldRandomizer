import type { IAsked } from "./IAsked.ts";

/** A question that the real hosts and the made-up one have to answer alike. */
export interface IQuestion {
    /** What the host is asked for. */
    readonly Name: string;

    /** The milliseconds after which an answer is late. An answer that never comes counts as late too. */
    readonly Limit: number;

    /**
     * Asks the host. The answer holds nothing that differs between two hosts that behave alike, and JSON can hold it.
     */
    readonly Ask: (asked: IAsked) => Promise<unknown>;

    /** The right answer, for a question about what the real host alone has, which the made-up one does not get. */
    readonly Expected?: unknown;
}