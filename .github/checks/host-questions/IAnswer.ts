/** What a host answered to a question. */
export interface IAnswer {
    /** The question. */
    readonly Name: string;

    /** The answer, as JSON holds it, or the text no answer. */
    readonly Answer: unknown;

    /** The milliseconds until the answer. */
    readonly Milliseconds: number;

    /** The milliseconds after which the answer is late. */
    readonly Limit: number;
}