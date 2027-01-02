/** A timer of the app. */
interface ITimer {
    /** The moment at which it acts. */
    readonly At: number;

    /** What it does. */
    readonly Act: () => void;

    /** The milliseconds between its calls, or null when it acts once. */
    readonly Every: number | null;
}

/** The moment at which the clock starts: June 15, 2026, 10:00 in the time zone of the machine. */
const _start = new Date(2026, 5, 15, 10).getTime();

/** The events whose times the app compares. */
const _timedEvents = ["pointerdown", "pointermove", "pointerup", "pointercancel", "mousedown", "click"] as const;

/** The first number of a timer of this clock, above those that a browser gives. */
const _firstNumber = 1_000_000_000;

/**
 * The clock that the app sees. Time stands still until the test lets it pass, and each timer then acts at its moment.
 * A timeout without a wait stays one of the browser.
 */
export class Clock {
    /** The running timers by their numbers. */
    private readonly _timers = new Map<number, ITimer>();

    /** The number of the last timer. */
    private _last = _firstNumber;

    /** The present moment. */
    private _now = _start;

    /** Puts the clock in the place of the timers and the date of the page. */
    Install(): void {
        this.ReplaceTimers();
        this.ReplaceDate(() => this._now);
        this.ShiftEvents(() => this._now - _start);
    }

    /** Lets the milliseconds pass. */
    Pass(milliseconds: number): void {
        const end = this._now + milliseconds;

        for (let next = this.Next(end); next !== undefined; next = this.Next(end)) {
            const [id, timer] = next;
            this._now = timer.At;

            if (timer.Every === null) {
                this._timers.delete(id);
            } else {
                this._timers.set(id, { ...timer, At: timer.At + timer.Every });
            }

            timer.Act();
        }

        this._now = end;
    }

    /** Forgets each timer, as the end of a page does. */
    Clear(): void {
        this._timers.clear();
    }

    /** The timer that acts first until the moment. */
    private Next(end: number): readonly [number, ITimer] | undefined {
        return [...this._timers].filter(([, timer]) => timer.At <= end)
            .sort(([firstId, first], [secondId, second]) => first.At - second.At || firstId - secondId)[0];
    }

    /** Keeps a timer that acts after the wait. */
    private Add(act: () => void, wait: number, isRepeated: boolean): number {
        this._last++;
        this._timers.set(this._last, { At: this._now + wait, Act: act, Every: isRepeated ? Math.max(wait, 1) : null });
        return this._last;
    }

    /** Replaces the functions of the window that start and stop timers. */
    private ReplaceTimers(): void {
        const start = window.setTimeout.bind(window);
        const stop = window.clearTimeout.bind(window);

        /** Stops a timer of this clock or of the browser. */
        const clear = (id?: number): void => {
            if (id !== undefined && !this._timers.delete(id)) {
                stop(id);
            }
        };
        const functions = [
            ["setTimeout", (act: (...values: readonly unknown[]) => void, wait = 0, ...values: readonly unknown[]) =>
                wait <= 0 ? start(act, 0, ...values) : this.Add(() => {
                    act(...values);
                }, wait, false)],
            ["setInterval", (act: (...values: readonly unknown[]) => void, wait = 0, ...values: readonly unknown[]) =>
                this.Add(() => {
                    act(...values);
                }, wait, true)],
            ["clearTimeout", clear],
            ["clearInterval", clear],
        ] as const;
        Object.assign(window, Object.fromEntries(functions));
    }

    /** Has each new date without a moment of its own tell the present moment. */
    private ReplaceDate(now: () => number): void {
        window.Date = new Proxy(Date, {
            /** Makes the date of the values, or that of the present moment. */
            construct: (date, values: ConstructorParameters<DateConstructor>) =>
                (values as readonly unknown[]).length === 0 ? new date(now()) : new date(...values),

            /** Gives the present moment for now, and each other member as it is. */
            get: (date, name): unknown => name === "now" ? now : Reflect.get(date, name),
        });
    }

    /**
     * Adds the time that passed until an event comes to the time of the event, so that two taps lie as far apart as the
     * test lets pass between them. The app reads the time of the first tap only at the second one.
     */
    private ShiftEvents(passed: () => number): void {
        const own = Object.getOwnPropertyDescriptor(Event.prototype, "timeStamp");
        const shifts = new WeakMap<Event, number>();

        if (own?.get === undefined) {
            throw new Error("The engine has no getter for the time of an event.");
        }

        _timedEvents.forEach(name => {
            window.addEventListener(name, event => {
                shifts.set(event, passed());
            }, { capture: true, passive: true });
        });
        Object.defineProperty(Event.prototype, "timeStamp", {
            configurable: true,

            /** The time of the event on this clock. */
            get(this: Event) {
                return Number(own.get?.call(this)) + (shifts.get(this) ?? passed());
            },
        });
    }
}