import type { Deed } from "./Deed.ts";
import type { IAnswerPair } from "./IAnswerPair.ts";

/** What the script of the questions tells the driver of the app, which replies to each message. */
export type PageMessage = {
    /** The page of the desktop app has started. The reply is an IQuestionStart. */
    readonly Kind: "Begin";
} | {
    /** A question needs a deed of the user or the system. The reply comes once it is done. */
    readonly Kind: "Do";

    /** The deed. */
    readonly Deed: Deed;
} | {
    /**
     * A question needs what the driver alone can read: the entries of the error log since the start of the app without
     * their times, the title that the system shows for the window, or the address that the app had a browser open.
     */
    readonly Kind: "ReadLog" | "ReadOpenedPage" | "ReadTitle";
} | {
    /** The visit before had the browser remember both files, where it can. */
    readonly Kind: "Kept";
} | {
    /** Both hosts have answered a question. */
    readonly Kind: "Answered";

    /** The answers. */
    readonly Pair: IAnswerPair;

    /** The name of the next question, or null after the last one. */
    readonly Next: string | null;
} | {
    /** The page asks nothing more, because it has all answers or because a question got none. */
    readonly Kind: "End";

    /** The kinds of the answers of the real host, as the guard of the made-up host names them. */
    readonly Kinds: readonly string[];
};