import { AsyncLocalStorage } from "node:async_hooks";
import type { ICheckResult } from "../../test-report/ICheckResult.ts";

/**
 * The failures that no try of a check caught, such as an error that the app logs after the end of its check. Each one
 * fails the part and names its check, and no retry takes it back.
 */
export class LateFailures {
    /** The name of the check to which the running code belongs. */
    private readonly _names = new AsyncLocalStorage<string>();

    /** The names of the checks that run now. */
    private readonly _running = new Set<string>();

    /** The failures so far, as results of their own. */
    private readonly _results: ICheckResult[] = [];

    /** The name of the check that started last. */
    private _last = "The start of the part";

    /** Takes each error and rejected promise that nothing handles from now on. */
    public constructor() {
        /** Notes the error under the check whose code caused it. */
        const note = (error: unknown): void => {
            const text = error instanceof Error ? error.stack ?? error.message : String(error);
            this.Add(this._names.getStore() ?? this._last, `Nothing handled this error: ${text}`);
        };
        process.on("unhandledRejection", note);
        process.on("uncaughtException", note);
        process.on("exit", code => {
            this._running.forEach(name => {
                console.error(`The test program ended with code ${String(code)} during the check: ${name}`);
            });
        });
    }

    /** Runs the try of the check of the name. */
    public async During<Result>(name: string, act: () => Promise<Result>): Promise<Result> {
        this._last = name;
        this._running.add(name);

        try {
            return await this._names.run(name, act);
        } finally {
            this._running.delete(name);
        }
    }

    /** Notes the failure of the check. The program then fails also when the part has already told its results. */
    public Add(name: string, failure: string): void {
        console.error(`FAILED outside of its tries: ${name}\n${failure}`);
        this._results.push({ Name: `${name} (outside of its tries)`, Tries: [failure] });
        process.exitCode = 1;
    }

    /** The failures so far, once the promises that already rejected told so. */
    public async Results(): Promise<readonly ICheckResult[]> {
        this._last = "The end of the part";
        await new Promise(resolve => {
            setImmediate(resolve);
        });
        return this._results;
    }
}