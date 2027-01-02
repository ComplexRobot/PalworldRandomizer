import { AsyncLocalStorage } from "node:async_hooks";
import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { PrintError } from "../../test-report/PrintError.ts";
import { AddToSummary } from "../../test-report/ReportPart.ts";
import type { CheckTry } from "./CheckTry.ts";
import { InWords } from "./InWords.ts";

/** The heading for what fails after the report. */
const _afterReport = "Failed after the report";

/**
 * The failures that show only after a check ended or beside it, such as an error that the app logs late and a promise
 * that nobody waits for. Each makes a failed try of the check from which it comes, which then runs again like any other
 * failed check.
 */
export class LateFailures {
    /** The try from which the running code comes. */
    private readonly _origin = new AsyncLocalStorage<CheckTry>();

    /** The tries that run now. */
    private readonly _running = new Set<CheckTry>();

    /** The failures from before the first try. */
    private readonly _others: ICheckResult[] = [];

    /** The try that started last. */
    private _last: CheckTry | undefined;

    /** Whether the part was reported. */
    private _isReported = false;

    /** The try from which the running code comes, or undefined outside of one. */
    public get Current(): CheckTry | undefined {
        return this._origin.getStore();
    }

    /** Watches the test program from now on until its end. */
    public Watch(): void {
        process.on("uncaughtException", (error: unknown) => {
            this.AddFromProgram(`an error that nothing caught: ${InWords(error)}`);
        });
        process.on("unhandledRejection", (reason: unknown) => {
            this.AddFromProgram(`a promise that nobody waited for failed: ${InWords(reason)}`);
        });
        process.on("exit", code => {
            if (!this._isReported) {
                process.exitCode = 1;
                const names = [...this._running].map(({ Name: name }) => name).join("; ");
                console.error(`The test program ended with ${String(code)} before its report, during ${names}.`);
            } else if (code !== 0) {
                console.error(`The test program ended with ${String(code)}.`);
            }
        });
    }

    /** Runs the try, so that each of its failures belongs to it. */
    public async Follow(attempt: CheckTry, run: () => Promise<void>): Promise<void> {
        // After a crash of the test program, this line alone names the check.
        console.log(`starts: ${attempt.Name}`);
        this._running.add(attempt);
        this._last = attempt;

        try {
            await this._origin.run(attempt, run);
        } finally {
            this._running.delete(attempt);
        }
    }

    /** Makes each of the tries a failed one. */
    public Add(tries: readonly CheckTry[], failure: string): void {
        const text = `Late failure of ${tries.map(({ Name: name }) => name).join("; ")}: ${failure}`;
        console.error(text);
        tries.forEach(attempt => {
            attempt.Fail(`Late failure: ${failure}`);
        });

        if (this._isReported) {
            this.AddAfterReport(text);
        }
    }

    /** Fails the part for what shows after its report, when no check can run again, and says so in the summary. */
    public AddAfterReport(failure: string): void {
        process.exitCode = 1;
        AddToSummary(`#### ${_afterReport}\n\n- ${failure.replaceAll(/\s+/gu, " ")}`);
        PrintError(_afterReport, failure);
    }

    /**
     * Gives the failures that belong to no check, for the report. Each failure after it gives the test program an exit
     * code for an error.
     */
    public Take(): readonly ICheckResult[] {
        this._isReported = true;
        return this._others;
    }

    /** Adds a failure of the test program to the try from which it comes, or else to those that run or ran last. */
    public AddFromProgram(failure: string): void {
        const last = this._last === undefined ? [] : [this._last];
        const running = this._running.size === 0 ? last : [...this._running];
        const tries = this.Current === undefined ? running : [this.Current];
        this.Add(tries, failure);

        if (tries.length === 0) {
            this._others.push({ Name: "The test program starts", Tries: [failure] });
        }
    }
}