import { LogicalPosition, type Window } from "@tauri-apps/api/window";

/** A move of the window along with the pointer, from the press of the left button on an element until its release. */
export class WindowMove {
    /** The window. */
    private readonly _window: Window;

    /** The press of the button. */
    private readonly _press: PointerEvent;

    /** Settles with the place of the window at the press, or with null for a maximized window, which stays. */
    private readonly _start: Promise<LogicalPosition | null>;

    /** The last event of the pointer. */
    private _pointer: PointerEvent;

    /** Whether the window is on its way to the pointer. */
    private _isMoving = false;

    /** Starts the move of the window at the press on the element. */
    public constructor(window: Window, press: PointerEvent, element: Element) {
        this._window = window;
        this._press = press;
        this._pointer = press;
        this._start = this.Place();
        const released = new AbortController();
        element.setPointerCapture(press.pointerId);
        element.addEventListener("lostpointercapture", () => {
            released.abort();
        }, { once: true });
        element.addEventListener("pointermove", event => {
            if (event instanceof PointerEvent) {
                this._pointer = event;
                void this.Follow();
            }
        }, { signal: released.signal });
    }

    /** The place of the window in the pixels of the page, or null when it is maximized. */
    private async Place(): Promise<LogicalPosition | null> {
        if (await this._window.isMaximized()) {
            return null;
        }

        const place = await this._window.outerPosition();
        return place.toLogical(await this._window.scaleFactor());
    }

    /** Moves the window by the distance of the pointer from the press, and again when the pointer moved meanwhile. */
    private async Follow(): Promise<void> {
        const start = await this._start;

        if (start === null || this._isMoving) {
            return;
        }

        this._isMoving = true;
        let reached = this._press;

        while (reached !== this._pointer) {
            reached = this._pointer;
            await this._window.setPosition(new LogicalPosition(
                start.x + reached.screenX - this._press.screenX, start.y + reached.screenY - this._press.screenY));
        }

        this._isMoving = false;
    }
}