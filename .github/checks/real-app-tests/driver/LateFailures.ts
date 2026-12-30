import { AsyncLocalStorage } from "node:async_hooks";
import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { InWords } from "./InWords.ts";

/** What a failure is called that belongs to no check. */
const _noCheck = "the test program";

/**
 * The failures that show only after a check ended or beside it, such as an error that the app logs late and a promise
 * that nobody waits for. Each fails the part, also when the check passed or passes later, and names the check.
 */
export class LateFailures {
    /** The name of the check from which the running code comes. */
    private readonly _origin = new AsyncLocalStorage<string>();

    /** The checks that run now. */
    private readonly _running = new Set<string>();

    /** The failures so far. */
    private readonly _failures: ICheckResult[] = [];

    /** Whether the part was reported. */
    private _isReported = false;

    /** Watches the test program from now on until its end. */
    public Watch(): void {
        process.on("uncaughtException", (error: unknown) => {
            this.Add(this._origin.getStore(), `an error that nothing caught: ${InWords(error)}`);
        });
        process.on("unhandledRejection", (reason: unknown) => {
            this.Add(this._origin.getStore(), `a promise that nobody waited for failed: ${InWords(reason)}`);
        });
        process.on("exit", code => {
            if (!this._isReported) {
                process.exitCode = 1;
                console.error(`The test program ended with ${String(code)} before its report, during ${this.Running}.`);
            } else if (code !== 0) {
                console.error(`The test program ended with ${String(code)}.`);
            }
        });
    }

    /** Runs the check of the name, so that each of its failures has the name. */
    public async Follow(name: string, run: () => Promise<void>): Promise<void> {
        // After a crash of the test program, this line alone names the check.
        console.log(`starts: ${name}`);
        this._running.add(name);

        try {
            await this._origin.run(name, run);
        } finally {
            this._running.delete(name);
        }
    }

    /** Adds a failure of the check of the name, or of those that run now. */
    public Add(name: string | undefined, failure: string): void {
        const result = { Name: `Late failure of ${name ?? this.Running}`, Tries: [failure] };
        console.error(`${result.Name}: ${failure}`);
        this._failures.push(result);
        // Counts also after the report.
        process.exitCode = 1;
    }

    /** Gives the failures for the report. Those after it still give the test program an exit code for an error. */
    public Take(): readonly ICheckResult[] {
        this._isReported = true;
        return this._failures;
    }

    /** The checks that run now, in words. */
    private get Running(): string {
        return this._running.size === 0 ? _noCheck : [...this._running].join("; ");
    }
}