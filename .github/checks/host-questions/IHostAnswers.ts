import type { IAnswer } from "./IAnswer.ts";

/** What one host answered to all questions. */
export interface IHostAnswers {
    /** The answers in the order of the questions. */
    readonly Answers: readonly IAnswer[];

    /** The kinds of the answers, as the guard of the made-up host names them. */
    readonly Kinds: readonly string[];
}