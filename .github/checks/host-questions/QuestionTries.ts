import type { ICheckResult } from "../test-report/ICheckResult.ts";
import { MostTries } from "../test-report/MostTries.ts";

/** The tries of all questions of one situation. Each start of the app is a try of the questions that are still open. */
export class QuestionTries {
    /** The name of the start itself, whose failure leaves every question open. */
    private readonly _start: string;

    /** The tries of each question by its name. */
    private readonly _tries = new Map<string, (string | null)[]>();

    /** The names of the questions without a right answer in the last start. */
    private _open: ReadonlySet<string>;

    /** The number of the starts so far. */
    private _starts = 0;

    /** Takes the name of the start itself. */
    public constructor(start: string) {
        this._start = start;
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
     * Notes what is wrong with each answer of a start, or null for a right one. Counts a wrong answer to a question
     * that was right before too, and fails an open question that the start brought no answer to.
     */
    public Note(answers: ReadonlyMap<string, string | null>): void {
        const isFirst = this._open.has(this._start);
        const wrong = new Set<string>();
        this._starts++;

        for (const [name, problem] of answers) {
            if (isFirst || this._open.has(name) || problem !== null) {
                this.Add(name, problem);
            }

            if (problem !== null) {
                wrong.add(name);
            }
        }

        for (const name of [...this._open].filter(open => !answers.has(open))) {
            this.Add(name, "This start brought no answer.");
            wrong.add(name);
        }

        this._open = wrong;
    }

    /** Adds a try of the question. */
    private Add(name: string, problem: string | null): void {
        this._tries.set(name, [...this._tries.get(name) ?? [], problem]);
    }
}