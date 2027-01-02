import { type ChildProcess, fork } from "node:child_process";
import { once } from "node:events";
import Path from "node:path";
import { pathToFileURL } from "node:url";
import { MillisecondsPerSecond } from "../Renderer/MillisecondsPerSecond.ts";
import type { IFileRun } from "./IFileRun.ts";
import type { ILateError } from "./ILateError.ts";
import type { IProcessEnd } from "./IProcessEnd.ts";
import type { ITestResult } from "./ITestResult.ts";
import { IsTestMessage, type TestMessage } from "./TestMessage.ts";

/** The seconds after which a file that has not ended counts as hung, and so does a process that was told to end. */
const _limit = 60;

/** The exit code of the test runner of Node.js when a test failed or an error came after its test. */
const _failed = 1;

/** The options of Node.js. The warning concerns the mock timers, and would count as an error that a test logs. */
const _options: readonly string[] = [
    "--disable-warning=ExperimentalWarning",
    "--max-old-space-size=2048",
    "--max-semi-space-size=64",
    `--test-reporter=${pathToFileURL(Path.join(import.meta.dirname, "TestReporter.ts")).href}`,
];

/** Whether the message tells of an error that nothing caught, or that something logged after its test file. */
function IsLateError(message: TestMessage): message is ILateError {
    return message.Kind === "LateError";
}

/** Whether the message tells of a failure, which the exit code of the process then tells too. */
function IsFailed(message: TestMessage): boolean {
    return IsLateError(message) || message.Kind === "TestEnded" && message.Result.Failure !== null
        || message.Kind === "FileEnded" && message.Failure !== null;
}

/** A process that runs test files one after the other. */
export class TestProcess {
    /** The process. */
    private readonly _process: ChildProcess;

    /** The end of the process and of its messages. */
    private readonly _closed: Promise<unknown>;

    /** What the process told so far. */
    private readonly _messages: TestMessage[] = [];

    /** Whether the process told anything yet. */
    private _hasStarted = false;

    /** Whether the process was ended because it took longer than the limit. */
    private _isOverLimit = false;

    /** Starts the process, which runs nothing before it has loaded the tests. */
    public constructor() {
        this._process = fork(Path.join(import.meta.dirname, "StartTests.ts"), { execArgv: [..._options] });
        this._closed = once(this._process, "close");
        this._process.on("message", (message: unknown) => {
            if (IsTestMessage(message)) {
                this._messages.push(message);
            }
        });
    }

    /** Whether the process can run another file. */
    private get IsRunning(): boolean {
        return this._process.exitCode === null && this._process.signalCode === null;
    }

    /** Has the process load the bundle of the test files. */
    public Load(bundle: string): void {
        this._process.send(bundle);
    }

    /**
     * Runs the test file. When the process hangs, crashes or ends during that, the file fails. Throws an error when the
     * process does not even start, because no file can run then, and when it sends something else than a message.
     */
    public async Run(file: string): Promise<IFileRun> {
        const { promise: failure, resolve, reject } = Promise.withResolvers<string | null>();
        const results: ITestResult[] = [];
        let running = "before its first test";

        /** Notes what the process tells. */
        const onMessage: (message: unknown) => void = message => {
            this._hasStarted = true;

            if (!IsTestMessage(message)) {
                reject(new Error(`A process of the tests sent ${JSON.stringify(message)} during ${file}, which has the `
                    + "form of no message in TestMessage.ts."));
                return;
            }

            switch (message.Kind) {
                case "TestStarted":
                    running = `during "${message.Name}"`;
                    break;
                case "TestEnded":
                    results.push(message.Result);
                    break;
                case "FileEnded":
                    resolve(message.Failure ?? (results.length === 0 ? "The file ran no test." : null));
                    break;
                case "LateError":
                case "Diagnostic":
                    // The end of the process tells these.
                    break;
            }
        };

        /** Ends the run after the end of the process. */
        const onExit: () => void = () => {
            if (this._hasStarted) {
                resolve(`The process ended ${running}, ${this.EndInWords()}.`);
            } else {
                reject(new Error("The process of the tests did not start. The log says why."));
            }
        };
        this._process.on("message", onMessage).on("exit", onExit);

        try {
            this._process.send(file);
            return { Failure: await this.WithinLimit(failure), Results: results };
        } finally {
            this._process.off("message", onMessage).off("exit", onExit);
        }
    }

    /** Lets the process end once its work is done, and returns how it ended. */
    public async End(): Promise<IProcessEnd> {
        if (this.IsRunning) {
            // The process ends after a message that names no file.
            this._process.send("");
        }

        await this.WithinLimit(this._closed);
        const { exitCode: code } = this._process;
        const isGood = code === 0 || code === _failed && this._messages.some(IsFailed);
        return {
            Failure: isGood ? null : `The process ended after the last test of the file, ${this.EndInWords()}.`,
            LateErrors: this.ReadLateErrors(),
        };
    }

    /** The late errors, each with what Node.js says of the test that started its work. */
    private ReadLateErrors(): ReadonlyMap<string, string> {
        const diagnostics = this._messages.flatMap(message => message.Kind === "Diagnostic" ? [message.Text] : []);
        const byFile = Map.groupBy(this._messages.filter(IsLateError), ({ File: file }) => file);
        return new Map([...byFile].map(([file, errors]) => {
            const failures = errors.flatMap(({ Error: error, Failure: failure }) =>
                [...diagnostics.filter(text => text.includes(`"${error}"`)), failure]);
            return [file, failures.join("\n")] as const;
        }));
    }

    /** Waits for the end of the work, and ends the process when that takes longer than the limit. */
    private async WithinLimit<T>(work: Promise<T>): Promise<T> {
        const limit = setTimeout(() => {
            this._isOverLimit = true;
            this._process.kill("SIGKILL");
        }, _limit * MillisecondsPerSecond);

        try {
            return await work;
        } finally {
            clearTimeout(limit);
        }
    }

    /** How the process ended. */
    private EndInWords(): string {
        const { exitCode: code, signalCode: signal } = this._process;
        return this._isOverLimit ? `because that took over ${String(_limit)} seconds`
            : `with ${signal ?? String(code)}, for which the log can hold a reason`;
    }
}