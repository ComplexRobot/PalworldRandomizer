/** A script that the driver sends to a page in Safari. */
export interface IPageScript {
    /** The number, which the answer repeats. */
    readonly Id: number;

    /** The body of an async function. */
    readonly Body: string;
}