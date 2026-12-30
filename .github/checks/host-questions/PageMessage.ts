import type { Deed } from "./Deed.ts";
import type { IHostAnswers } from "./IHostAnswers.ts";

/** What the script of the questions tells the driver of the app, which replies to each message. */
export type PageMessage = {
    /** The page has started. The reply is an IQuestionStart. */
    readonly Kind: "Begin";
} | {
    /** A question needs a deed of the user or the system. The reply comes once it is done. */
    readonly Kind: "Do";

    /** The deed. */
    readonly Deed: Deed;
} | {
    /** A question needs the error log. The reply holds its entries since the start of the app, without their times. */
    readonly Kind: "ReadLog";
} | {
    /** The visit before had the browser remember both files, where it can. */
    readonly Kind: "Kept";
} | {
    /** Both hosts have answered. */
    readonly Kind: "Answers";

    /** The answers of the real host. */
    readonly Real: IHostAnswers;

    /** The answers of the made-up host. */
    readonly MadeUp: IHostAnswers;
};