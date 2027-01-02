import { UnfinishedTry } from "../../test-report/Deadline.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import type { IListedTest } from "./IListedTest.ts";
import type { ITestResult } from "./ITestResult.ts";

/** What the runner knows of one test so far. */
export class TestState {
    /** The name of the test in the report. */
    readonly Name: string;

    /** The test, or null for the check that a page opens and closes without an error. */
    readonly Test: IListedTest | null;

    /** The names of the suspects. */
    private readonly _suspects = new Set<string>();

    /** The end of each try: null for one that passed, and else what went wrong. */
    private readonly _tries: (string | null)[] = [];

    /** The milliseconds of the first try. */
    private _time = 0;

    /** How often the first try started the app. */
    private _starts = 0;

    /** Whether a try runs now. */
    private _isRunning = false;

    /** Creates the state of a test that did not run yet. */
    constructor(name: string, test: IListedTest | null) {
        this.Name = name;
        this.Test = test;
    }

    /**
     * The tests that ran before on the same page. They can have caused the error of this one, and then fail as well
     * once this one passes alone.
     */
    get Suspects(): ReadonlySet<string> {
        return this._suspects;
    }

    /** Whether the test needs a page with a touch screen. */
    get NeedsTouch(): boolean {
        return this.Test?.HasTouch === true;
    }

    /** Whether the last try failed and another one is left. */
    get NeedsTry(): boolean {
        return this._tries.length > 0 && this._tries.length < MostTries && this._tries.at(-1) !== null;
    }

    /** Whether the test passed in its first try and did not run again. */
    get PassedAtOnce(): boolean {
        return this._tries.length === 1 && this._tries[0] === null;
    }

    /** Whether the test failed on a page with others and then passed alone. */
    get PassedAlone(): boolean {
        return this._tries.length === 2 && this._tries[1] === null;
    }

    /** The number of the present or the next try. */
    get TryNumber(): number {
        return this._tries.length + 1;
    }

    /** What went wrong in the first try. */
    get FirstFailure(): string {
        return this._tries[0] ?? "";
    }

    /** What the report tells of the test. A try that still runs counts as failed. */
    get Result(): ITestResult {
        const tries = this._isRunning ? [...this._tries, UnfinishedTry] : [...this._tries];
        return { Name: this.Name, Tries: tries, Time: this._time, Starts: this._starts };
    }

    /** Adds the tests of the names to the suspects. */
    AddSuspects(names: readonly string[]): void {
        names.forEach(name => this._suspects.add(name));
    }

    /** Begins a try. */
    Begin(): void {
        this._isRunning = true;
    }

    /** Ends the try, and prints at once what went wrong. */
    End(failure: string | null, time: number, starts: number): void {
        if (this._tries.length === 0) {
            this._time = time;
            this._starts = starts;
        }

        this._isRunning = false;
        this._tries.push(failure);

        if (failure !== null) {
            this.Print(failure);
        }
    }

    /** Makes a failed try of the last one, because of an error that came after its end. */
    FailLast(text: string): void {
        const last = this._tries.pop() ?? null;
        this._tries.push(last === null ? text : `${last}\n${text}`);
        this.Print(text);
    }

    /** Prints why the last try failed. */
    private Print(text: string): void {
        console.log(`Try ${String(this._tries.length)} failed: ${this.Name}\n${text.replaceAll(/^/gm, "    ")}`);
    }
}