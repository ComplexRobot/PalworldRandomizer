import Assert from "node:assert/strict";
import type { App } from "../driver/App.ts";
import type { InputStep } from "../driver/InputStep.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { IWindowState } from "../driver/IWindowState.ts";
import { LateError } from "../driver/LateError.ts";
import { Limits } from "../driver/Limits.ts";
import type { Stage } from "../driver/Stage.ts";
import { StateInWords } from "../driver/StateInWords.ts";
import type { WindowPlace } from "./WindowPlace.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** A point of the screen or a way on it. */
type Point = readonly [number, number];

/** How often a drag may start again that the system took over beside the pointer. */
const _mostDrags = 3;

/** How long a drag tries to reach its goal before it starts again, in milliseconds. */
const _dragLimit = 1000;

/**
 * How long the window may take to follow the first move, in milliseconds. Each later move gets twice as long, because
 * Mutter follows late on a busy machine, and a move away before that would undo the last one again and again.
 */
const _followLimit = 60;

/** The least distance between two presses that no system takes for a double-click. */
const _pressDistance = 10;

/** How many pixels to the right of the press the pointer goes at once after the release of a quick press. */
const _wayAfterRelease = 40;

/** How many pixels to the right of the pressed place, which moved with the window, a later move goes. */
const _laterWay = 45;

/** How far a drag goes before it waits for the system, beyond the reach of a click. */
const _firstMove = 10;

/** The most pixels of a step of a hand. */
const _glideStep = 40;

/** The parts of its way after which a fast drag tells its place. */
export const QuickParts: readonly number[] = [0.25, 0.5, 0.75, 1];

/**
 * How far a fast drag goes beyond its quick steps. Mutter leaves the window where it is when the pointer comes back to
 * the point at which Mutter took the drag over, which is one of these steps.
 */
export const Overshoot = 3;

/** Where the window is. */
export function PlaceOf(state: IWindowState): WindowPlace {
    return [state.Left, state.Top, state.Width, state.Height];
}

/** The place after a drag by the way that moves the window. */
function Moved([left, top, width, height]: WindowPlace, [right, down]: Point): WindowPlace {
    return [left + right, top + down, width, height];
}

/** The drags of the window by its tab strip and its edges. */
export class WindowMoves {
    /** The app. */
    private readonly _app: App;

    /** What counts the drags that started again. */
    private readonly _stage: Stage;

    /** The last press on the strip. */
    private _lastPress: Point = [-_pressDistance, 0];

    /** Moves the window of the app. */
    public constructor(app: App, stage: Stage) {
        this._app = app;
        this._stage = stage;
    }

    /**
     * A point of the empty part of the strip, away from the last press there. Two presses near each other would count
     * as a double-click unless the time for one had passed.
     */
    public async EmptyStrip(): Promise<Point> {
        await this._app.Window("a mouse that no program holds", state =>
            !state.IsMouseHeld && state.IsDragged !== true);
        const { Width: width, Left: left } = this._app.System.State;
        const scale = this._app.Scale;
        const spot = await this._app.Until("the empty strip", (wide: number, last: number, distance: number) => {
            const entries = probe.All(".tab-strip .strip-entry, .tab-strip .strip-button")
                .map(entry => entry.getBoundingClientRect());
            const [first] = entries;
            const end = probe.All(".strip-end")[0]?.getBoundingClientRect().left ?? 0;
            const start = Math.max(...entries.filter(entry => entry.top === first?.top && entry.right <= end)
                .map(entry => entry.right));
            const middle = Math.round((start + end) / 2);
            const free = [middle, middle - 1.5 * distance, middle + 1.5 * distance].find(place =>
                Math.abs(place - last) > distance && place > start + 2 && place < end - 2);
            return Math.abs(innerWidth - wide) <= 1 && first !== undefined && free !== undefined
                ? { Left: free, Top: Math.round(first.top + first.height / 2) } : null;
        }, width / scale, (this._lastPress[0] - left) / scale, _pressDistance / scale);
        this._lastPress = this._app.OnScreen(spot);
        return this._lastPress;
    }

    /** Counts a drag that starts again because of the problem. */
    public CountRepeat(problem: unknown): void {
        this._stage.CountRepeat(`${String(problem)}\n${this._app.System.History}`);
    }

    /** Requires that the window comes to the place, and is still there once everything so far had its effect. */
    public async RequirePlace(what: string, place: WindowPlace): Promise<void> {
        const text = `${what}: the window at ${place.join(", ")}`;
        await this._app.Window(text, now => this.IsNear(now, place) && !now.IsMouseHeld);
        const state = await this._app.Settled();
        Assert.ok(this.IsNear(state, place), `${text}, but ${StateInWords(state)}`);
        // The app takes the next press by the size of its page.
        await this._app.WaitForScale(this._app.Scale);
    }

    /** Clicks the empty strip twice, the second time once the page took the first click. */
    public async DoubleClickStrip(): Promise<void> {
        await this._app.ClickAt(await this.EmptyStrip());
        await this._app.Until("the first click", () => probe.Heard.some(event => event.Type === "mouseup"));
        await this._app.Input({ Down: 1 }, { Up: 1 });
    }

    /**
     * Presses the strip, moves the pointer both right and down and releases the button in the same moment. The window
     * has to go the way and not follow the pointer after the release.
     */
    public async QuickPress(distance: number, way: number): Promise<void> {
        const before = PlaceOf(await this._app.Settled());
        const [left, top] = await this.EmptyStrip();
        await this._app.Press([left, top]);
        // The release follows the move at once, so that it is there before the app asks for the button.
        await this._app.Input({ Move: [left + distance, top + distance] }, { Up: 1 }, { Pause: 1 },
            { Move: [left + _wayAfterRelease, top] });
        const goal = Moved(before, [way, way]);
        await this.RequirePlace(`a quick press by ${String(distance)}`, goal);
        const last = [left + way + _laterWay, top + way] as const;
        await this._app.Input({ Move: last });
        await this._app.HeardMove(last);
        await this.RequirePlace(`a move after a quick press by ${String(distance)}`, goal);
    }

    /**
     * Drags the strip in four quick steps, and requires that the window goes exactly as far and stays there. A move in
     * the moment in which Windows takes the drag over leaves the window beside the pointer, about once in 700
     * drags. Such a drag starts again, and an app that does so each time still fails.
     */
    public async FastDrag(distance: number): Promise<void> {
        let tries = 1;

        // A second drag goes the other way, or several of them would push the window against the end of the screen.
        while (!await this.TryFastDrag(tries % 2 === 1 ? distance : -distance, tries === _mostDrags)) {
            tries++;
        }
    }

    /**
     * Presses the point of an edge of the window, which the page does not hear of, and drags it by the way until the
     * window has its goal.
     */
    public async DragEdge(what: string, from: Point, way: Point, goal: WindowPlace): Promise<void> {
        const start = PlaceOf(await this._app.Settled()).join();
        const [right, down] = [Math.sign(way[0]) * _firstMove, Math.sign(way[1]) * _firstMove];
        await this._app.Input({ Move: from }, { Down: 1 });
        // Windows tells that it took over. It would count the way of the edge only from a later point.
        await this._app.Window(`${what}: the start of the drag by the system`, state => state.IsDragged !== false);
        await this._app.Settled();
        // Mutter takes the drag only while the pointer is near the press.
        await this.MoveUntil(`${what}: the first move of the edge`, [from[0] + right, from[1] + down], Limits.Step,
            state => PlaceOf(state).join() !== start);
        await this.Glide([from[0] + right, from[1] + down], [from[0] + way[0], from[1] + way[1]]);
        await this.MoveUntil(`${what}: the window at ${goal.join()}`, [from[0] + way[0], from[1] + way[1]],
            Limits.Step, state => PlaceOf(state).join() === goal.join());
    }

    /**
     * Drags the window by the point across the screen to the other point until the state passes the test, and holds it
     * there.
     */
    public async DragAcross(from: Point, to: Point, test: (state: IWindowState) => boolean): Promise<void> {
        const way = [to[0] - from[0], to[1] - from[1]] as const;
        await this.TakeHold(from, way);
        await this.Glide(from, to);
        await this.MoveUntil("a window that follows the pointer", to, Limits.Step, test);
    }

    /**
     * Moves the held pointer from the point to the other one in the small steps of a hand. Both window managers of
     * Linux let a window stay behind that has to change its size by hundreds of pixels at once.
     */
    private async Glide(from: Point, to: Point): Promise<void> {
        const way = [to[0] - from[0], to[1] - from[1]] as const;
        const count = Math.ceil(Math.max(Math.abs(way[0]), Math.abs(way[1])) / _glideStep);
        await this._app.Input(...[...Array(count).keys()].flatMap((at): readonly InputStep[] => {
            const part = (at + 1) / count;
            return [{ Pause: 8 }, { Move: [Math.round(from[0] + way[0] * part), Math.round(from[1] + way[1] * part)] }];
        }));
    }

    /**
     * Presses the point and moves a little on the way, and returns once the system had the time to take the drag over.
     * A window manager takes it only while the pointer is near the press.
     */
    private async TakeHold([left, top]: Point, [right, down]: Point): Promise<void> {
        await this._app.Press([left, top]);
        await this._app.Input({ Move: [left + _firstMove * Math.sign(right), top + _firstMove * Math.sign(down)] });
        await this._app.Window("the start of the drag by the system", state => state.IsDragged !== false);
        await this._app.Settled();
    }

    /** Presses the point and moves on by the way in quick steps, with the button held at the end. */
    private async DragFast([left, top]: Point, [right, down]: Point): Promise<void> {
        await this._app.Press([left, top]);

        const { DragPause: pause } = this._app.System;

        if (pause > 0) {
            await this._app.Input({ Pause: pause });
        }

        await this._app.Input(...QuickParts.flatMap((part): readonly InputStep[] =>
            [{ Pause: 4 }, { Move: [Math.round(left + right * part), Math.round(top + down * part)] }]));
        // Windows tells that it took over. A move in that moment can leave the window beside the pointer.
        await this._app.Window("the start of the drag by the system", state => state.IsDragged !== false);
    }

    /**
     * Drags once. Returns whether the window came to the goal in time, and fails instead at the last try. The app puts
     * the window under the pointer before the window manager takes the drag over, so the window goes first to a place
     * near the goal, which only the window manager can do. A release before leaves xfwm4 in a drag without a button
     * (#568).
     */
    private async TryFastDrag(distance: number, isLast: boolean): Promise<boolean> {
        const place = PlaceOf(await this._app.Settled());
        const [left, top] = await this.EmptyStrip();
        const what = `a fast drag by ${String(distance)}`;
        await this.DragFast([left, top], [distance, distance]);

        try {
            await this.HandOver(what, place);

            for (const way of [distance + 2 * Overshoot, distance + Overshoot]) {
                const goal = Moved(place, [way, way]);
                await this.MoveUntil(`${what}: the window at ${goal.join(", ")}`, [left + way, top + way], _dragLimit,
                    state => this.IsNear(state, goal));
            }
        } catch (error: unknown) {
            if (isLast || !(error instanceof LateError)) {
                throw error;
            }

            this.CountRepeat(error);
            return false;
        } finally {
            await this._app.Input({ Up: 1 });
        }

        await this.RequirePlace(what, Moved(place, [distance + Overshoot, distance + Overshoot]));
        return true;
    }

    /**
     * Waits until the window left its place, which shows that the app or the web view handed the drag over. The pointer
     * could otherwise be beyond the quick steps by then, at a point to which Mutter would not bring the window back.
     * On macOS the app hands the drag over at the press.
     */
    private async HandOver(what: string, place: WindowPlace): Promise<void> {
        if (this._app.System.DragPause === 0) {
            await this._app.Window(`${what}: the window away from ${place.join(", ")}`,
                state => PlaceOf(state).join() !== place.join(), _dragLimit);
            await this._app.Settled();
        }
    }

    /** Whether the window is at the place, as exactly as the window manager moves it. */
    private IsNear(state: IWindowState, place: WindowPlace): boolean {
        const [left, top, ...size] = PlaceOf(state);
        const error = this._app.System.MoveError;
        return Math.abs(left - place[0]) <= error && Math.abs(top - place[1]) <= error
            && size.join() === place.slice(2).join();
    }

    /** Moves the held pointer to the point, and away and back to it, until the state passes the test. */
    private async MoveUntil(what: string, [left, top]: Point, limit: number,
        test: (state: IWindowState) => boolean): Promise<void> {
        const end = performance.now() + limit;
        let patience = _followLimit;

        while (!await this.MoveOnce(what, [left, top], patience, test)) {
            if (performance.now() > end) {
                throw new LateError(
                    `${what}: not within ${String(limit)} ms, but ${StateInWords(this._app.System.State)}`);
            }

            patience *= 2;
            await this._app.Input({ Move: [left + 8, top + 8] });
            await this._app.Settled();
        }
    }

    /** Moves the held pointer to the point, and returns whether the state passes the test in time and goes on to. */
    private async MoveOnce(what: string, point: Point, limit: number,
        test: (state: IWindowState) => boolean): Promise<boolean> {
        await this._app.Input({ Move: point });
        const isThere = await this._app.Window(what, test, limit).then(() => true, (error: unknown) => {
            if (error instanceof LateError) {
                return false;
            }

            throw error;
        });
        return isThere && test(await this._app.Settled());
    }
}