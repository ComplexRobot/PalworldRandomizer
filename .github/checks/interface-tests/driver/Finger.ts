import type { CDPSession } from "playwright-core";
import { MillisecondsPerSecond } from "../../../../PalworldRandomizer.DomRenderer/Renderer/MillisecondsPerSecond.ts";
import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";

/** The seconds between two touches of a user, after which Chromium takes them for no double tap. */
const _pause = 1;

/** The seconds that a finger rests before it leaves, after which Chromium lets the scrolled page stop with it. */
const _rest = 0.1;

/** One finger on a page of Chromium. */
export class Finger {
    /** The session of the DevTools protocol, the only one that offers a finger that moves. */
    private readonly _session: CDPSession;

    /** The seconds by which the touches lie ahead of the clock. */
    private _ahead = 0;

    /** Creates the finger over the page of the session. */
    constructor(session: CDPSession) {
        this._session = session;
    }

    /** Touches the screen for a moment, as the second tap of a double tap if asked. */
    async Tap(place: IPoint, isSecond: boolean): Promise<void> {
        await Promise.all([isSecond ? this.Send("touchStart", place) : this.Down(place), this.Send("touchEnd", null)]);
    }

    /** Moves on to the place. */
    Move(place: IPoint): Promise<void> {
        return this.Send("touchMove", place);
    }

    /**
     * Leaves the screen after a rest. A finger that leaves while it moves lets the page scroll on for a while, and the
     * next touch then only stops the page and clicks nothing.
     */
    Up(): Promise<void> {
        this._ahead += _rest;
        return this.Send("touchEnd", null);
    }

    /**
     * Comes down as the first touch in a while. Chromium drops the click of a tap that follows another one close by
     * within 300 ms, and the tests are faster than that. So each touch tells Chromium a time later than its own.
     */
    Down(place: IPoint): Promise<void> {
        this._ahead += _pause;
        return this.Send("touchStart", place);
    }

    /** Sends the event with the finger at the place, or with no finger. */
    private async Send(type: "touchStart" | "touchMove" | "touchEnd", place: IPoint | null): Promise<void> {
        await this._session.send("Input.dispatchTouchEvent", {
            type, touchPoints: place === null ? [] : [{ x: place.Left, y: place.Top }],
            timestamp: Date.now() / MillisecondsPerSecond + this._ahead,
        });
    }
}