import type { ICheckResult } from "../test-report/ICheckResult.ts";
import { MostTries } from "../test-report/MostTries.ts";

/** The tries of all questions of one situation. Each start of the app is a try of the questions that are still open. */
export class QuestionTries {
    /** The tries of each question by its name. */
    private readonly _tries = new Map<string, (string | null)[]>();

    /** The names of the questions without a right answer in the last start. */
    private _open: ReadonlySet<string>;

    /** The number of the starts so far. */
    private _starts = 0;

    /** Takes the name of the start itself, which is open until a start is in order. */
    public constructor(start: string) {
        this._open = new Set([start]);
    }

    /** Whether another start has to ask again. */
    public get NeedsStart(): boolean {
        return this._open.size > 0 && this._starts < MostTries;
    }

    /** The questions with their tries. */
    public get Checks(): readonly ICheckResult[] {
        return [...this._tries].map(([name, tries]) => ({ Name: name, Tries: tries }));
    }

    /**
     * Notes what is wrong with each answer of a start, or null for a right one. A question that was right before gets
     * another try only for a wrong answer, and an open one that the start brought no answer to fails.
     */
    public Note(answers: ReadonlyMap<string, string | null>): void {
        const missing = [...this._open].filter(name => !answers.has(name))
            .map(name => [name, "This start brought no answer."] as const);
        const tried = [...answers, ...missing];
        this._starts++;
        tried.filter(([name, problem]) => !this._tries.has(name) || this._open.has(name) || problem !== null)
            .forEach(([name, problem]) => {
                this.Add(name, problem);
            });
        this._open = new Set(tried.filter(([, problem]) => problem !== null).map(([name]) => name));
    }

    /** Adds a try of the question. */
    private Add(name: string, problem: string | null): void {
        this._tries.set(name, [...this._tries.get(name) ?? [], problem]);
    }
}