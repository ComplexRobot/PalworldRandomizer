import { AsyncLocalStorage } from "node:async_hooks";
import { DescribeError } from "./DescribeError.ts";
import type { TestMessage } from "./TestMessage.ts";

/**
 * Tells the process that started this one each error that nothing catches, and each one that something logs after its
 * test file. Work that no test waits for can end when another file runs or after the last one, so each error is told
 * with the file that started the work.
 */
export class LateErrors {
    /** The file that started what runs now. */
    private readonly _files = new AsyncLocalStorage<string>();

    /** The file that ran last. */
    private _last = "";

    /** Whether the tests of that file are over. */
    private _isOver = true;

    /** Whether nothing caught an error since the last look at the exit code. */
    private _hasUncaught = false;

    /** Listens to the errors from now on. */
    public constructor() {
        ["uncaughtException", "unhandledRejection"].forEach(event => {
            process.on(event, (error: unknown) => {
                this._hasUncaught = true;
                this.Tell(error);
            });
        });
    }

    /** Whether what runs now belongs to a file whose tests are over. */
    public get IsLate(): boolean {
        return this._isOver || (this._files.getStore() ?? this._last) !== this._last;
    }

    /** Runs the tests of the file. */
    public async Run(file: string, tests: () => Promise<void>): Promise<void> {
        this._last = file;
        this._isOver = false;
        await this._files.run(file, tests);
    }

    /**
     * Notes that the tests of the file are over. Throws an error when they left an exit code that means a failure. The
     * test runner of Node.js sets one itself for an error that nothing caught.
     */
    public End(): void {
        this._isOver = true;
        const { exitCode: code = 0 } = process;
        const hasUncaught = this._hasUncaught;
        process.exitCode = undefined;
        this._hasUncaught = false;

        if (code !== 0 && !hasUncaught) {
            throw new Error(`The tests of the file left the exit code ${String(code)}.`);
        }
    }

    /** Tells the error. */
    public Tell(error: unknown): void {
        const file = this._files.getStore() ?? this._last;
        const message: TestMessage = {
            Kind: "LateError", File: file, Error: String(error), Failure: DescribeError(error),
        };
        process.send?.(message);
    }
}