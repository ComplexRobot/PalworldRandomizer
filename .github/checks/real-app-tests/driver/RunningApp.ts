import type { ChildProcess } from "node:child_process";
import { createInterface } from "node:readline";
import type { Readable } from "node:stream";
import type { IJsonReader } from "./IJsonReader.ts";
import type { InputStep } from "./InputStep.ts";
import type { ISystem } from "./ISystem.ts";
import type { IWindowState } from "./IWindowState.ts";
import { Limits } from "./Limits.ts";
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

/** The letter of an order with input. */
const _inputKind = "I";

/** How many of the last states and inputs the text of a failure shows. */
const _historyLength = 25;

/** The line in which the app tells that a phase of its start ended. */
const _phaseLine = /^Phase (\w+) \d+$/;

/** An app that runs, with the probe that tells of its windows, takes the input and asks its page. */
export abstract class RunningApp implements ISystem {
    /** ISystem. */
    public abstract readonly Modifier: string;

    /** The process of the app. */
    public readonly Process: ChildProcess;

    /** Settles with the exit code once the app ended, null after a signal. */
    public readonly Ended: Promise<number | null>;

    /** What the app wrote so far. */
    public Output = "";

    /** The states and the input so far, each after the milliseconds since the start. */
    private readonly _history: string[] = [];

    /** When the app started. */
    private readonly _start = performance.now();

    /** What to call after each change of the state and each line of the app. */
    private readonly _listeners = new Set<() => void>();

    /** The orders without an answer, by their numbers. */
    private readonly _orders = new Map<number, IOpenOrder>();

    /** The number of the last order. */
    private _number = 0;

    /** The state that the probe told last. */
    private _state: IWindowState | null = null;

    /** Listens to the process, whose output goes into two pipes. */
    protected constructor(process: ChildProcess) {
        this.Process = process;
        this.Ended = new Promise(resolve => {
            process.once("exit", resolve);
        });
        this.Ended.then(() => {
            this.CloseOrders();
        }).catch(console.error);
        this.Hear(process.stdout);
        this.Hear(process.stderr);
    }

    /** ISystem. */
    public get State(): IWindowState {
        if (this._state === null) {
            throw new Error(`The probe told no state of the window yet. The app wrote ${this.Output}`);
        }

        return this._state;
    }

    /** The last states and inputs. */
    public get History(): string {
        return this._history.slice(-_historyLength).join("\n");
    }

    /** ISystem. */
    public abstract Evaluate(script: string): Promise<string>;

    /** ISystem. */
    public abstract EvaluateInApp(script: string): Promise<string>;

    /** The processes that the app and its own processes started, with their names. */
    public abstract Family(): Promise<readonly Readonly<{ Id: number; Name: string }>[]>;

    /** Whether the process of the number runs. */
    public abstract IsRunning(id: number): boolean;

    /** Stops the process of the number, as an endless loop does, or lets it go on. */
    public abstract Hold(id: number, isHeld: boolean): Promise<void>;

    /** Ends the app at once with all that it started, also an app that it started in its place. */
    public abstract Kill(): void;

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
        await this.Order("B", `${label}\n`);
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
        this.Ended.then(code => {
            reject(new Error(`the app ended with the code ${String(code)}`));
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
        return promise;
    }

    /** Takes a line of the probe. */
    protected Take(text: string): void {
        const reader: IJsonReader<IProbeLine> = JSON;
        const line = reader.parse(text);

        if (line.State !== undefined) {
            this._state = line.State;
            this.Note(JSON.stringify(line.State));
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
                : { Error: `the app ended with the code ${String(this.Process.exitCode)} and wrote ${this.Output}` });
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