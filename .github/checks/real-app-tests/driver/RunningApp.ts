import type { ChildProcess } from "node:child_process";
import { createInterface } from "node:readline";
import type { Readable } from "node:stream";
import type { IJsonReader } from "./IJsonReader.ts";
import type { InputStep } from "./InputStep.ts";
import type { ISystem } from "./ISystem.ts";
import type { IWindowState } from "./IWindowState.ts";
import { Limits } from "./Limits.ts";
import { StateInWords } from "./StateInWords.ts";
import { Within } from "./Waits.ts";

/** A line of the probe: a new state of the windows, or the answer to the order with the number. */
interface IProbeLine {
    /** The state. */
    readonly State?: IWindowState;

    /** The number of the order. */
    readonly Id?: number;

    /** The answer. */
    readonly Value?: string;

    /** Why the order failed. */
    readonly Error?: string;
}

/** An order that waits for its answer. */
interface IOpenOrder {
    /** The letter of the order. */
    readonly Kind: string;

    /** Takes the answer. */
    readonly Resolve: (value: string) => void;

    /** Takes the failure. */
    readonly Reject: (error: Error) => void;
}

/** The state of an app whose probe told none yet. */
const _noWindow: IWindowState = { Left: 0, Top: 0, Width: 0, Height: 0, Title: "", IsVisible: false, IsActive: false,
    IsMaximized: false, IsMinimized: false, IsMouseHeld: false, IsDragged: null, IsPageInPlace: false, PopUpCount: 0,
    Dialogs: [] };

/** How many of the last characters that the app wrote the text of a failure shows. */
const _outputLength = 1500;

/** The letters of the orders that run a script. */
const _scriptKinds: readonly string[] = ["E", "A"];

/** The letter of an order with input. */
const _inputKind = "I";

/** How many states and inputs around the last press the text of a failure shows, and how many of the last ones. */
const _historyLengths = { BeforePress: 8, FromPress: 14, Last: 6 } as const;

/** The line in which the app tells that a phase of its start ended. */
const _phaseLine = /^Phase (\w+) \d+$/;

/** An app that runs, with the probe that tells of its windows, takes the input and asks its page. */
export abstract class RunningApp implements ISystem {
    /** ISystem. */
    public abstract readonly Modifier: string;

    /** ISystem. */
    public abstract readonly MoveError: number;

    /** The process of the app. */
    public readonly Process: ChildProcess;

    /** Settles with the exit code once the app ended, null after a signal. */
    public readonly Ended: Promise<number | null>;

    /** What the app wrote so far. */
    public Output = "";

    /** The states and the input so far, each after the milliseconds since the start. */
    private readonly _history: string[] = [];

    /** Whether a check or the driver asked for the end of the app. */
    private _isEndExpected = false;

    /** When the app started. */
    private readonly _start = performance.now();

    /** What to call after each change of the state and each line of the app. */
    private readonly _listeners = new Set<() => void>();

    /** The orders without an answer, by their numbers. */
    private readonly _orders = new Map<number, IOpenOrder>();

    /** The number of the last order. */
    private _number = 0;

    /** The state that the probe told last. */
    private _state = _noWindow;

    /** Listens to the process, whose output goes into two pipes. */
    protected constructor(process: ChildProcess) {
        this.Process = process;
        this.Ended = new Promise(resolve => {
            process.once("exit", resolve);
        });
        process.once("exit", () => {
            this.CloseOrders();
        });
        this.Hear(process.stdout);
        this.Hear(process.stderr);
    }

    /** ISystem. */
    public get State(): IWindowState {
        return this._state;
    }

    /** The last states and inputs. */
    public get History(): string {
        const { BeforePress: before, FromPress: after, Last: last } = _historyLengths;
        const press = this._history.findLastIndex(entry => entry.includes(" d1"));
        const start = press < 0 ? 0 : Math.max(0, press - before);
        const end = press < 0 ? after : press + after;
        return [...this._history.slice(start, end), ...this._history.slice(end).slice(-last),
            `The app ${this.EndInWords()} and wrote: ${this.Output.slice(-_outputLength)}`].join("\n");
    }

    /** What was wrong with the end of an app that ended although nobody asked it to, or null. */
    public get EndProblem(): string | null {
        const { exitCode: code, signalCode: signal } = this.Process;
        const isOver = code !== null || signal !== null;
        return isOver && !this._isEndExpected ? `the app ${this.EndInWords()} by itself and wrote: ${this.Output}`
            : null;
    }

    /** ISystem. */
    public abstract Evaluate(script: string): Promise<string>;

    /** ISystem. */
    public abstract EvaluateInApp(script: string): Promise<string>;

    /** The processes that the app and its own processes started, with their names. */
    public abstract Family(): Promise<readonly Readonly<{ Id: number; Name: string }>[]>;

    /** What the open message of the app says, as a user reads it. */
    public abstract MessageText(): Promise<string>;

    /** Whether the process of the number runs. */
    public abstract IsRunning(id: number): boolean;

    /** Stops the process of the number, as an endless loop does, or lets it go on. */
    public abstract Hold(id: number, isHeld: boolean): Promise<void>;

    /** Ends the app at once with all that it started, also an app that it started in its place. */
    protected abstract EndAll(): void;

    /** The text that orders the step of input from the probe. */
    protected abstract OrderOf(step: InputStep): string;

    /** Hands the text to the probe. */
    protected abstract Send(text: string): void;

    /** ISystem. */
    public async Input(steps: readonly InputStep[]): Promise<void> {
        const orders = steps.map(step => this.OrderOf(step)).join(" ");
        this.Note(`input ${orders}`);
        await this.Order(_inputKind, `${orders}\n`);
    }

    /** ISystem. */
    public async Settle(): Promise<void> {
        await this.Order("S", "\n");
    }

    /** ISystem. */
    public async Select(path: string): Promise<void> {
        await this.Order("C", `${path}\n`);
    }

    /** ISystem. */
    public async ChooseType(name: string): Promise<void> {
        await this.Order("T", `${name}\n`);
    }

    /** ISystem. */
    public async ClickMessageButton(label: string): Promise<void> {
        const labels = this.State.Dialogs.flatMap(dialog => dialog.Buttons);
        // A mark stands before the letter that the keyboard takes, another one on Linux than on Windows.
        const found = labels.find(shown => shown.replaceAll(/[_&]/gu, "") === label);

        if (found === undefined) {
            throw new Error(`No open message has the button ${label}. It has ${JSON.stringify(labels)}.`);
        }

        await this.Order("B", `${found}\n`);
    }

    /** ISystem. */
    public async Minimize(): Promise<void> {
        await this.Order("M", "\n");
    }

    /** ISystem. */
    public async Restore(): Promise<void> {
        await this.Order("R", "\n");
    }

    /** ISystem. */
    public Follow(listener: () => void): () => void {
        this._listeners.add(listener);
        return () => {
            this._listeners.delete(listener);
        };
    }

    /** Ends the app at once with all that it started, also an app that it started in its place. */
    public Kill(): void {
        this._isEndExpected ||= this.EndProblem === null;
        this.EndAll();
    }

    /** Waits until the app ended, and gives its exit code, null after a signal. */
    public End(): Promise<number | null> {
        this._isEndExpected = true;
        return Within(Limits.Load, "the end of the app", this.Ended);
    }

    /** Counts the requests of the page to the app from now on, where EndRequests needs that. */
    public WatchRequests(): Promise<void> {
        return Promise.resolve();
    }

    /** Returns once the page can go away without harm to the app. */
    public EndRequests(): Promise<void> {
        return Promise.resolve();
    }

    /** How often the app told so far that the phase ended. */
    public PhaseCount(name: string): number {
        return this.Output.split("\n").filter(line => _phaseLine.exec(line)?.[1] === name).length;
    }

    /** Waits until the app told for the time of the count that the phase ended. Fails when the app ends before. */
    public async Phase(name: string, count = 1, limit: number = Limits.Load): Promise<void> {
        const { promise, resolve, reject } = Promise.withResolvers<null>();

        /** Looks at the output. */
        const look = (): void => {
            if (this.PhaseCount(name) >= count) {
                resolve(null);
            }
        };
        const stop = this.Follow(look);
        look();
        this.Ended.then(() => {
            reject(new Error(`the app ${this.EndInWords()}`));
        }).catch(reject);

        try {
            await Within(limit, "the end of the phase", promise);
        } catch (error: unknown) {
            throw new Error(`the phase ${name} for the time ${String(count)}: the app wrote ${this.Output}`,
                { cause: error });
        } finally {
            stop();
        }
    }

    /** Sends the order of the letter, and gives its answer. */
    protected Order(kind: string, rest: string): Promise<string> {
        this._number++;
        const { promise, resolve, reject } = Promise.withResolvers<string>();
        this._orders.set(this._number, { Kind: kind, Resolve: resolve, Reject: reject });
        this.Send(`${kind} ${String(this._number)} ${rest}`);
        // A script in the page has a limit of its own.
        return _scriptKinds.includes(kind) ? promise : Within(Limits.Load, `the answer to the order ${kind}`, promise);
    }

    /** Takes a line of the probe. */
    protected Take(text: string): void {
        const reader: IJsonReader<IProbeLine> = JSON;
        const line = reader.parse(text);

        if (line.State !== undefined) {
            this._state = line.State;
            this.Note(`window ${StateInWords(line.State)}`);
            this.Tell();
        } else if (line.Id !== undefined) {
            const order = this._orders.get(line.Id);
            this._orders.delete(line.Id);
            this.Answer(order, line);
        }
    }

    /** Hands the answer in the line to the order. */
    private Answer(order: IOpenOrder | undefined, line: IProbeLine): void {
        if (line.Error === undefined) {
            order?.Resolve(line.Value ?? "null");
        } else {
            order?.Reject(new Error(line.Error));
        }
    }

    /** Fails each open order once the app ended. Input can end the app before the probe answers, so that passes. */
    private CloseOrders(): void {
        this._orders.forEach(order => {
            this.Answer(order, order.Kind === _inputKind ? {}
                : { Error: `the app ${this.EndInWords()} and wrote ${this.Output}` });
        });
        this._orders.clear();
        this.Tell();
    }

    /** Keeps each line of the stream. */
    private Hear(stream: Readable | null): void {
        if (stream === null) {
            return;
        }

        createInterface(stream).on("line", line => {
            this.Output += `${line}\n`;
            this.Tell();
        });
    }

    /** How the app ended, if it did. */
    private EndInWords(): string {
        const { exitCode: code, signalCode: signal } = this.Process;
        return code === null && signal === null ? "still runs" : `ended with ${String(code ?? signal)}`;
    }

    /** Adds the entry to the history. */
    private Note(entry: string): void {
        this._history.push(`${String(Math.round(performance.now() - this._start))} ${entry}`);
    }

    /** Calls the listeners. */
    private Tell(): void {
        this._listeners.forEach(listener => {
            listener();
        });
    }
}