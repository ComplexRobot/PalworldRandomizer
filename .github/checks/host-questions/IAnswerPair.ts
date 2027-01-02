import type { IAnswer } from "./IAnswer.ts";

/** What both hosts answered to one question. */
export interface IAnswerPair {
    /** The answer of the real host. */
    readonly Real: IAnswer;

    /** The answer of the made-up host, or the right one to a question that only the real host gets. */
    readonly MadeUp: IAnswer;
}