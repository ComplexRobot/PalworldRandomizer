import type { IAnswerPair } from "./IAnswerPair.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import type { PageMessage } from "./PageMessage.ts";

/** What the page of one start told so far, so that no answer is lost when the start breaks off. */
export class StartRecord {
    /** The answers of both hosts so far. */
    private readonly _pairs: IAnswerPair[] = [];

    /** The kinds of the answers of the real host, which come at the end. */
    private _kinds: readonly string[] = [];

    /** The question that comes next, or null after the last one. */
    private _next: string | null = "the first one";

    /** Notes the answers to a question, the end, or that a visit without questions did its work. */
    public Note(message: Extract<PageMessage, { readonly Kind: "Answered" | "End" | "Kept" }>): void {
        if (message.Kind === "Answered") {
            this._pairs.push(message.Pair);
            this._next = message.Next;
        } else if (message.Kind === "End") {
            this._kinds = message.Kinds;
        } else {
            this._next = null;
        }
    }

    /** What the start brought, with why it broke off, if it did, and what went wrong beside the answers. */
    public Outcome(problem: string | null, late: readonly string[], entries: readonly string[]): IStartOutcome {
        const reason = problem ?? (this._next === null ? null : "The start ended after a question without an answer.");
        return {
            Pairs: this._pairs, Kinds: this._kinds, Late: late, Entries: entries, Starts: 1,
            Broken: reason && `${reason}\nIt did not get to this question: ${this._next ?? "none, only to the end"}`,
        };
    }
}