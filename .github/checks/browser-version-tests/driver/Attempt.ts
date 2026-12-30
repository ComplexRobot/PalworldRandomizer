import { UnfinishedTry } from "../../test-report/Deadline.ts";

/** One try of a test. */
export class Attempt {
    /** The name of the test. */
    public readonly Test: string;

    /** What went wrong, in the order in which it came. */
    private readonly _failures: string[] = [];

    /** Whether the steps have ended. */
    private _hasEnded = false;

    /** Takes the name of the test. */
    public constructor(test: string) {
        this.Test = test;
    }

    /** Everything that went wrong, or null when nothing did. A try without an end counts as failed. */
    public get Failure(): string | null {
        const failures = this._hasEnded ? this._failures : [...this._failures, UnfinishedTry];
        return failures.length === 0 ? null : failures.join("\n");
    }

    /** Notes a failed step with what the app showed, or an error that no step waited for. It can come after the end. */
    public Fail(text: string): void {
        this._failures.push(text);
    }

    /** Notes that the steps have ended. */
    public End(): void {
        this._hasEnded = true;
    }
}