import type { ChildProcess } from "node:child_process";
import { createInterface } from "node:readline";
import type { Readable } from "node:stream";
import { Within } from "../../host-questions/Within.ts";
import type { ICommand } from "./ICommand.ts";
import type { IDesktopSystem } from "./IDesktopSystem.ts";
import type { InputStep } from "./InputStep.ts";
import type { IProcess } from "./IProcess.ts";
import type { IWindowState } from "./IWindowState.ts";
import { Limits } from "./Limits.ts";
import { Listeners } from "./Listeners.ts";
import { OpenOrders } from "./OpenOrders.ts";
import type { PhaseName } from "./PhaseName.ts";
import { LeftPress } from "./OrderOfStep.ts";
import { ProbeOrder } from "./ProbeOrder.ts";
import { ReadProbeLine } from "./ReadProbeLine.ts";
import { ReadWindowState } from "./ReadWindowState.ts";
import { StateInWords } from "./StateInWords.ts";
import { WaitForChange } from "./WaitForChange.ts";

/** The state of an app whose probe told none yet. */
const _noWindow: IWindowState = { Left: 0, Top: 0, Width: 0, Height: 0, Title: "", IsVisible: false, IsActive: false,
    IsMaximized: false, IsMinimized: false, IsMouseHeld: false, IsDragged: null, IsHung: null, IsPageInPlace: false,
    PopUpCount: 0, Dialogs: [] };

/** How many of the last characters that the app wrote the text of a failure shows. */
const _outputLength = 1500;

/** The orders that run a script. */
const _scriptKinds: readonly string[] = [ProbeOrder.Evaluate, ProbeOrder.EvaluateInApp];

/** How many states and inputs around the last press the text of a failure shows, and how many of the last ones. */
const _historyLengths = { BeforePress: 8, FromPress: 14, Last: 6 } as const;

/** The line in which the app tells that a phase of its start ended. */
const _phaseLine = /^Phase (\w+) \d+$/;

/** An app that runs, with the probe that tells of its windows, takes the input and asks its page. */
export abstract class RunningApp implements IDesktopSystem {
    /** ISystem. */
    public abstract readonly Modifier: string;

    /** ISystem. */
    public abstract readonly HearsDragsLate: boolean;

    /** IDesktopSystem. */
    public abstract readonly MoveError: number;

    /** IDesktopSystem. */
    public abstract readonly DragPause: number;

    /** IDesktopSystem. */
    public abstract readonly TitleBarShift: number;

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
    private readonly _listeners = new Listeners();

    /** The orders without an answer. */
    private readonly _orders = new OpenOrders();

    /** The state that the probe told last. */
    private _state = _noWindow;

    /** Listens to the process, whose output goes into two pipes. */
    protected constructor(process: ChildProcess) {
        this.Process = process;
        this.Ended = new Promise(resolve => {
            process.once("exit", resolve);
        });
        process.once("exit", () => {
            this._orders.End(new Error(`the app ${this.EndInWords()} and wrote ${this.Output}`));
            this._listeners.Tell();
        });
        this.Hear(process.stdout);
        this.Hear(process.stderr);
    }

    /** IDesktopSystem. */
    public get State(): IWindowState {
        return this._state;
    }

    /** ISystem. */
    public get StateText(): string {
        return StateInWords(this.State);
    }

    /** Whether the process of the app ended. */
    public get HasEnded(): boolean {
        return this.Process.exitCode !== null || this.Process.signalCode !== null;
    }

    /** IDesktopSystem. */
    public get History(): string {
        const { BeforePress: before, FromPress: after, Last: last } = _historyLengths;
        const press = this._history.findLastIndex(entry => entry.includes(` ${LeftPress}`));
        const start = press < 0 ? 0 : Math.max(0, press - before);
        const end = press < 0 ? after : press + after;
        return [...this._history.slice(start, end), ...this._history.slice(end).slice(-last),
            `The app ${this.EndInWords()} and wrote: ${this.Output.slice(-_outputLength)}`].join("\n");
    }

    /** What was wrong with the end of an app that ended although nobody asked it to, or null. */
    public get EndProblem(): string | null {
        return this.HasEnded && !this._isEndExpected
            ? `the app ${this.EndInWords()} by itself and wrote: ${this.Output}` : null;
    }

    /** ISystem. */
    public abstract Evaluate(script: string): Promise<string>;

    /** IDesktopSystem. */
    public abstract EvaluateInApp(script: string): Promise<string>;

    /** The processes that the app and its own processes started, with their names. */
    public abstract Family(): Promise<readonly IProcess[]>;

    /** What the open message of the app says, as a user reads it. */
    public abstract MessageText(): Promise<string>;

    /** The windows of all programs that show above that of the app, for the text of a failure. */
    public abstract WindowsAbove(): Promise<string>;

    /** What saves a picture of the screen of the app in the PNG file, also while the app hangs or after its end. */
    public abstract PictureCommand(file: string): ICommand;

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

    /** ISystem. The input can end the app before the probe answers, which is no failure of the input. */
    public async Input(steps: readonly InputStep[]): Promise<void> {
        const orders = steps.map(step => this.OrderOf(step)).join(" ");
        this.Note(`input ${orders}`);
        const { HasEnded: hadEnded } = this;
        await this.Order(ProbeOrder.SendInput, orders).catch((error: unknown) => {
            if (hadEnded || !this.HasEnded) {
                throw error;
            }
        });
    }

    /** ISystem. */
    public async Settle(): Promise<void> {
        await this.Order(ProbeOrder.Settle);
    }

    /** ISystem. */
    public Follow(listener: () => void): () => void {
        return this._listeners.Follow(listener);
    }

    /** Ends the app at once with all that it started, also an app that it started in its place. */
    public Kill(): void {
        this._isEndExpected ||= this.EndProblem === null;
        this.EndAll();
    }

    /** Waits until the app ended, and gives its exit code, null after a signal. */
    public End(): Promise<number | null> {
        this._isEndExpected = true;
        return Within("the end of the app", this.Ended, Limits.Load);
    }

    /** The processes that the system started for the app, which Family leaves out. Only macOS has one. */
    public ProcessesOfSystem(): Promise<readonly IProcess[]> {
        return Promise.resolve([]);
    }

    /**
     * Whether the app crashes now: the system still keeps its process, to write its memory down. On macOS, nothing asks
     * for this.
     */
    public IsCrashing(): Promise<boolean> {
        return Promise.resolve(false);
    }

    /**
     * Brings the window to the front, where Windows and macOS can leave another program at the start. The window
     * managers of Linux put each new window there.
     */
    public BringToFront(): Promise<void> {
        return Promise.resolve();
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
    public PhaseCount(name: PhaseName): number {
        return this.Output.split("\n").filter(line => _phaseLine.exec(line)?.[1] === name).length;
    }

    /** Waits until the app told for the time of the count that the phase ended. Fails when the app ends before. */
    public async Phase(name: PhaseName, count = 1, limit: number = Limits.Load): Promise<void> {
        await WaitForChange(this, limit, () => {
            if (this.PhaseCount(name) >= count) {
                return true;
            }

            if (this.HasEnded) {
                throw new Error(`the app ${this.EndInWords()} before the phase ${name}, and wrote ${this.Output}`);
            }

            return false;
        }, () => [`the phase ${name} for the time ${String(count)}: not within ${String(limit)} ms. The app wrote`,
            this.Output].join(" "));
    }

    /** Sends the order of the letter with the rest of its line and the script below that, and gives its answer. */
    protected Order(kind: string, rest = "", script = ""): Promise<string> {
        const answer = this._orders.Add(number => {
            this.Send(`${kind} ${String(number)} ${rest}\n${script}`);
        });
        // App limits the scripts in the page, some of which wait for something.
        return _scriptKinds.includes(kind) ? answer : Within(`the answer to the order ${kind}`, answer, Limits.Load);
    }

    /** The state of the windows in the value. */
    protected ReadState(value: unknown): IWindowState {
        return ReadWindowState(value);
    }

    /** Takes a line of the probe. */
    protected Take(text: string): void {
        const line = ReadProbeLine(text, value => this.ReadState(value));

        if (line.State !== undefined) {
            this._state = line.State;
            this.Note(`window ${StateInWords(line.State)}`);
            this._listeners.Tell();
        } else if (line.Id !== undefined) {
            this._orders.Take({ ...line, Id: line.Id });
        }
    }

    /** Keeps each line of the stream. */
    private Hear(stream: Readable | null): void {
        if (stream === null) {
            return;
        }

        createInterface(stream).on("line", line => {
            this.Output += `${line}\n`;
            this._listeners.Tell();
        });
    }

    /** How the app ended, if it did. */
    private EndInWords(): string {
        const { exitCode: code, signalCode: signal } = this.Process;
        return this.HasEnded ? `ended with ${String(code ?? signal)}` : "still runs";
    }

    /** Adds the entry to the history. */
    private Note(entry: string): void {
        this._history.push(`${String(Math.round(performance.now() - this._start))} ${entry}`);
    }
}