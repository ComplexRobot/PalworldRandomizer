import { AsyncResource } from "node:async_hooks";

/** A call that waits for its time. */
interface IWait {
    /** The number by which the call can be taken back. */
    readonly Id: number;

    /** The time of the call in milliseconds. */
    readonly Time: number;

    /** The milliseconds between two calls, or null for a single one. */
    readonly Pause: number | null;

    /** Makes the call. */
    readonly Call: () => void;
}

/** A function that waits, with the values that it gets. */
type Waiting = (...values: unknown[]) => void;

/**
 * The most milliseconds over which the clock goes at once during a test. A longer timer is one of the app, such as that
 * of a toast. It takes its real time, so that a test sees when the app waits for it.
 */
const _longestJump = 1000;

/**
 * What keeps the process running without an end, because it only listens: the channels that React leaves open.
 * CloseChannels closes them after each file.
 */
const _listener = "MessagePort";

/** The most real milliseconds that a file may go on after its last test. */
const _longestEnd = 5000;

/**
 * The clock of the tests. It goes to the time of the next timer as soon as nothing else is left to do, so that no test
 * waits for a timer of up to a second. A timer still comes after each promise and event that is ready before it.
 */
export class TestClock {
    /** The milliseconds since the start of the process in real time. */
    private readonly _realTime = performance.now.bind(performance);

    /** Has a function run after the promises and events that are ready. */
    private readonly _afterReady = setImmediate;

    /** Has a function run after a real time. */
    private readonly _afterTime = setTimeout;

    /** Takes such a function back. */
    private readonly _stop = clearTimeout;

    /** Names what keeps the process running. */
    private readonly _activities = process.getActiveResourcesInfo.bind(process);

    /** The milliseconds by which this clock is ahead of real time. */
    private _lead = 0;

    /** The number of the newest call. */
    private _newestId = 0;

    /** Whether the clock looks for the next call already. */
    private _isLooking = false;

    /** Whether the last test of a file is over, after which the clock goes over any time at once. */
    private _isLate = false;

    /** What waits until the real time of a timer that is too far ahead for a jump. */
    private _realWait: ReturnType<typeof setTimeout> | undefined;

    /** The calls that wait. */
    private _waits: readonly IWait[] = [];

    /** Puts this clock in the place of the timers of Node.js. */
    public Start(): void {
        new Map<string, (...values: never[]) => unknown>([
            ["setTimeout", (call: Waiting, time?: number, ...values: unknown[]) => this.Add(call, time, values, false)],
            ["setInterval", (call: Waiting, time?: number, ...values: unknown[]) => this.Add(call, time, values, true)],
            ["clearTimeout", this.Remove.bind(this)],
            ["clearInterval", this.Remove.bind(this)],
        ]).forEach((value, name) => Object.defineProperty(globalThis, name,
            { value, configurable: true, writable: true }));
        performance.now = () => this._realTime() + this._lead;
        process.getActiveResourcesInfo = () => this._waits.map(() => "Timeout");
    }

    /**
     * Makes each call that still waits, however far ahead, and waits until nothing goes on that is not among the
     * activities, which were there before the file. Throws an error with what goes on when that takes too long.
     */
    public async RunOut(activities: readonly string[]): Promise<void> {
        this._isLate = true;
        const end = this._realTime() + _longestEnd;

        try {
            do {
                if (this._realTime() > end) {
                    throw new Error(`After the last test, ${String(this._waits.length)} timers and these activities go `
                        + `on without an end: ${this._activities().join(", ")}. Before the file, there were `
                        + `${activities.join(", ")}. Stop what the tests start.`);
                }

                this.Look();
                await new Promise<void>(resolve => {
                    this._afterReady(resolve);
                });
            } while (this.HasOthers(activities));
        } finally {
            this._isLate = false;
            this._waits = [];
        }
    }

    /** Names what goes on in the process, beside the timers of this clock and what is over at once. */
    public Activities(): readonly string[] {
        return this._activities().filter(name => name !== "Immediate");
    }

    /**
     * Whether more goes on than the activities. This has to count each Immediate, because Look always has one pending
     * while a timer waits.
     */
    private HasOthers(activities: readonly string[]): boolean {
        const present = Map.groupBy(this._activities().filter(name => name !== _listener), name => name);
        return [...present].some(([name, all]) => all.length > activities.filter(known => known === name).length);
    }

    /** Adds the call and returns its number. */
    private Add(call: Waiting, time: number | undefined, values: readonly unknown[], isRepeated: boolean): number {
        // Node.js waits at least a millisecond.
        const pause = Math.max(1, Number(time) || 0);
        this._newestId++;
        this._waits = [...this._waits, {
            Id: this._newestId,
            Time: performance.now() + pause,
            Pause: isRepeated ? pause : null,
            // Node.js then knows the test that started the timer. It would forget the test before it hears of an error
            // that leaves the call, so this tells the error itself.
            Call: AsyncResource.bind(() => {
                try {
                    call(...values);
                } catch (error) {
                    process.emit("uncaughtException", error instanceof Error ? error : new Error(String(error)));
                }
            }),
        }];
        this.Look();
        return this._newestId;
    }

    /** Takes the call with the number back. */
    private Remove(id: unknown): void {
        this._waits = this._waits.filter(wait => wait.Id !== Number(id));
    }

    /** Has the next call happen once nothing else is ready. */
    private Look(): void {
        this._stop(this._realWait);

        if (this._isLooking || this._waits.length === 0) {
            return;
        }

        this._isLooking = true;
        this._afterReady(() => this._afterReady(() => {
            this._isLooking = false;
            this.CallNext();
        }));
    }

    /** Goes to the time of the next call and makes it, or waits when that time is too far ahead. */
    private CallNext(): void {
        const [first, ...others] = this._waits;

        if (first === undefined) {
            return;
        }

        const next = others.reduce((earliest, wait) => wait.Time < earliest.Time ? wait : earliest, first);
        const ahead = Math.max(0, next.Time - this._realTime() - this._lead);

        if (!this._isLate && ahead > _longestJump) {
            this._realWait = this._afterTime(() => {
                this.Look();
            }, ahead);
            return;
        }

        this._lead += ahead;
        this._waits = this._waits.flatMap(wait => {
            if (wait !== next) {
                return [wait];
            }

            return next.Pause === null ? [] : [{ ...next, Time: next.Time + next.Pause }];
        });
        this.Look();
        next.Call();
    }
}