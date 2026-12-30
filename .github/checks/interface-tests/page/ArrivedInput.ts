import {
    Distance, type IPoint, PointOf,
} from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import type { PageInput } from "../driver/PageInput.ts";
import { Turn } from "./Waiting.ts";

/** The events that tell of an input. A finger's first move makes no touchmove in Chromium. */
const _events = ["mousemove", "mousedown", "mouseup", "wheel", "touchstart", "pointermove", "touchend", "keydown",
    "keyup", "input"] as const;

/** The event of each input. */
const _eventOf: Readonly<Record<PageInput["Kind"], (typeof _events)[number]>> = {
    Move: "mousemove", Press: "mousedown", Release: "mouseup", Wheel: "wheel", Tap: "touchend",
    FingerDown: "touchstart", FingerMove: "pointermove", FingerUp: "touchend", KeyDown: "keydown", KeyUp: "keyup",
    Text: "input",
};

/** The most pixels by which the place of an event can differ from that of its input. */
const _tolerance = 1;

/** The inputs of which an engine can make one event out of several. */
const _melting: readonly PageInput["Kind"][] = ["Move", "Wheel", "FingerMove"];

/** The milliseconds after which an input that did not arrive counts as lost. */
const _limit = 5_000;

/** The number of events that a failure names. */
const _trailLength = 6;

/** The finger of the event, or null for another event. */
function TouchOf(event: Event): Touch | null {
    return "changedTouches" in event && event.changedTouches instanceof TouchList ? event.changedTouches.item(0) : null;
}

/** Whether the event tells of an input: one of the browser, and no pointer event that a mouse or a pen makes too. */
function TellsInput(event: Event): boolean {
    return event.isTrusted && (!(event instanceof PointerEvent) || event.pointerType === "touch");
}

/** Counts the inputs of the driver that arrived in the page. */
export class ArrivedInput {
    /** The number of events of each kind. */
    private readonly _counts = new Map<string, number>();

    /** The last events, for the text of a failure. */
    private readonly _trail: string[] = [];

    /** Where the last event of each name happened. */
    private readonly _places = new Map<string, IPoint>();

    /** Starts a timer of the browser itself, since the clock of the test takes the place of its timers later. */
    private readonly _startTimer = window.setTimeout.bind(window);

    /** Stops a timer of the browser itself. */
    private readonly _stopTimer = window.clearTimeout.bind(window);

    /** Tells the present wait of an event. */
    private _tell: (() => void) | null = null;

    /** Starts to count. */
    Watch(): void {
        _events.forEach(name => {
            window.addEventListener(name, event => {
                if (TellsInput(event)) {
                    this.Take(event);
                }
            }, { capture: true, passive: true });
        });
    }

    /** The last events. */
    get Trail(): string {
        return this._trail.join(", ");
    }

    /** Forgets the last events. */
    Clear(): void {
        this._trail.length = 0;
    }

    /** Settles once the events of the inputs that the call of send starts arrived. Several moves can arrive as one. */
    async Await(inputs: readonly PageInput[], send: () => Promise<unknown>): Promise<void> {
        const wanted = this.Wanted(inputs);
        const { promise, resolve, reject } = Promise.withResolvers<undefined>();
        const timer = this._startTimer(() => {
            reject(new Error(`the page did not get all of ${JSON.stringify(inputs).slice(0, 300)}`));
        }, _limit);

        /** Settles the wait with the event that completes the inputs. */
        this._tell = () => {
            if (this.HasAll(wanted) && this.IsAtEnd(inputs)) {
                resolve(undefined);
            }
        };
        send().catch(reject);

        try {
            await promise;
        } finally {
            this._stopTimer(timer);
        }

        await Turn();
    }

    /** Whether as many events of each kind as wanted arrived. */
    private HasAll(wanted: ReadonlyMap<string, number>): boolean {
        return [...wanted].every(([name, count]) => this.Count(name) >= count);
    }

    /** Whether the last move of the pointer and of the finger arrived. An engine can melt those before into it. */
    private IsAtEnd(inputs: readonly PageInput[]): boolean {
        return (["Move", "FingerMove"] as const).every(kind => {
            const end = inputs.filter((input): input is Extract<PageInput, IPoint> => "Left" in input)
                .findLast(input => input.Kind === kind);
            const place = this._places.get(_eventOf[kind]);
            return end === undefined || place !== undefined && Distance(end, place) <= _tolerance;
        });
    }

    /** The count that each event reaches once the inputs arrived. */
    private Wanted(inputs: readonly PageInput[]): ReadonlyMap<string, number> {
        const wanted = new Map<string, number>();
        inputs.forEach(({ Kind: kind }) => {
            const name = _eventOf[kind];
            const isFirst = !wanted.has(name);

            if (isFirst || !_melting.includes(kind)) {
                wanted.set(name, (wanted.get(name) ?? this.Count(name)) + 1);
            }
        });
        return wanted;
    }

    /** The number of events of the name so far. */
    private Count(name: string): number {
        return this._counts.get(name) ?? 0;
    }

    /** Counts the event and keeps it for the text of a failure. */
    private Take(event: Event): void {
        this._counts.set(event.type, this.Count(event.type) + 1);
        const point = event instanceof MouseEvent ? event : TouchOf(event);

        if (point !== null) {
            this._places.set(event.type, PointOf(point));
        }

        const target = event.target instanceof Element ? event.target : document.documentElement;
        const key = event instanceof KeyboardEvent ? ` ${event.key}` : "";
        this._trail.push(`${event.type}${key} on ${target.id || target.className || target.tagName}`);
        this._trail.splice(0, this._trail.length - _trailLength);
        this._tell?.();
    }
}