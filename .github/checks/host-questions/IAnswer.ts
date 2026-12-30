/** What a host answered to a question. */
export interface IAnswer {
    /** The question. */
    readonly Name: string;

    /** The answer, as JSON holds it, or null when Failure says why none came. */
    readonly Answer: unknown;

    /** Why the question has no answer, because it broke or none came, or null when it has one. */
    readonly Failure: string | null;

    /** The milliseconds until the answer or the failure. */
    readonly Milliseconds: number;

    /** The milliseconds after which the answer is late. */
    readonly Limit: number;
}