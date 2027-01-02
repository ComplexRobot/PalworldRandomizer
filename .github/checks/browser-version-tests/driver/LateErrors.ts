import { AsyncLocalStorage } from "node:async_hooks";
import { ErrorText } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import type { Attempt } from "./Attempt.ts";

/** The most milliseconds for which the end of the tests waits for late errors. */
const _longestWait = 30_000;

/**
 * Makes each error that no step waits for, such as a promise that rejects after the end of its test, a failure of the
 * try to which it belongs.
 */
export class LateErrors {
    /** The try to which the running code belongs. */
    private readonly _attempt = new AsyncLocalStorage<Attempt>();

    /** The tries that run at the moment. */
    private readonly _running = new Set<Attempt>();

    /** The last try of each test by its name. */
    private readonly _latest = new Map<string, Attempt>();

    /** Whether every try has its result. */
    private _isOver = false;

    /** Listens from now on, and fails a program that ends before every try has its result. */
    public constructor() {
        process.on("unhandledRejection", error => {
            this.Take(error);
        });
        process.on("uncaughtException", error => {
            this.Take(error);
        });
        process.on("exit", () => {
            if (!this._isOver) {
                const names = [...this._running].map(attempt => attempt.Test);
                console.error(`The tests ended without a result of: ${names.join("; ")}`);
                process.exitCode = 1;
            }
        });
    }

    /** Runs the steps as those of the try. */
    public async Watch<Result>(attempt: Attempt, steps: () => Promise<Result>): Promise<Result> {
        this._running.add(attempt);
        this._latest.set(attempt.Test, attempt);

        try {
            return await this._attempt.run(attempt, steps);
        } finally {
            this._running.delete(attempt);
        }
    }

    /** Waits until nothing is left in the program from which an error could still come, or for the longest wait. */
    public async Settle(): Promise<void> {
        await new Promise<void>(resolve => {
            const timer = setTimeout(End, _longestWait);

            /** Ends the wait. */
            function End(): void {
                process.off("beforeExit", End);
                clearTimeout(timer);
                resolve();
            }

            // Without this timer, Node.js tells that it has nothing left to do.
            timer.unref();

            // After it told that once, it tells it again only when something ran in between.
            setImmediate(() => {
                process.on("beforeExit", End);
            });
        });
    }

    /** Notes that every try has its result. */
    public End(): void {
        this._isOver = true;
    }

    /** Fails the try of the error. One that belongs to no try fails those that run, or the last one of each test. */
    private Take(error: unknown): void {
        const text = `A late error: ${ErrorText(error)}`;
        const own = this._attempt.getStore();
        const others = this._running.size > 0 ? this._running : this._latest.values();
        const attempts = own === undefined ? [...others] : [own];
        attempts.forEach(attempt => {
            console.error(`FAILED late: ${attempt.Test}\n${text}`);
            attempt.Fail(text);
        });
    }
}