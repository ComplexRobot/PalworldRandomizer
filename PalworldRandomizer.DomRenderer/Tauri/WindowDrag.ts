import { LogicalPosition, type PhysicalPosition } from "@tauri-apps/api/dpi";

/** What a drag needs of Tauri's window. Tauri's own declaration loses the type of the place. */
declare interface IDraggedWindow {
    /** Whether the window is maximized. */
    isMaximized(): Promise<boolean>;

    /** The place of the window in the pixels of the screen. */
    outerPosition(): Promise<PhysicalPosition>;

    /** The number of pixels of the screen for each pixel of the page. */
    scaleFactor(): Promise<number>;

    /** Moves the window to the place. */
    setPosition(place: LogicalPosition): Promise<void>;

    /** Has the system move the window with the pointer until the release of the button. */
    startDragging(): Promise<void>;
}

/**
 * A drag of the window that the window manager of Linux takes over from the page at the first move of the pointer. If
 * it took over at the press, it would miss the release of a short click and move the window until the next one. It
 * counts the distance from where the pointer is when it takes over, so the page first moves the window as far as the
 * pointer went.
 */
export class WindowDrag {
    /** The window. */
    private readonly _window: IDraggedWindow;

    /** The press of the button. */
    private readonly _press: MouseEvent;

    /** Ends the part of the page in the drag, at the release of the button or when the window manager takes over. */
    private readonly _end = new AbortController();

    /** The last event of the pointer. */
    private _pointer: MouseEvent;

    /** Starts the drag at the press. Hands fail each error of the drag. */
    public constructor(window: IDraggedWindow, press: MouseEvent, fail: (error: unknown) => void) {
        this._window = window;
        this._press = press;
        this._pointer = press;
        document.addEventListener("mouseup", () => {
            this._end.abort();
        }, { signal: this._end.signal });
        document.addEventListener("mousemove", move => {
            this.Follow(move, fail);
        }, { signal: this._end.signal });
    }

    /** Notes where the pointer is, and hands the drag over at its first move. */
    private Follow(move: MouseEvent, fail: (error: unknown) => void): void {
        const last = this._pointer;

        if (move.screenX === last.screenX && move.screenY === last.screenY) {
            return;
        }

        this._pointer = move;

        if (last === this._press) {
            this.HandOver().catch(fail);
        }
    }

    /**
     * Moves the window to the pointer and lets the window manager go on from there, unless the button is released by
     * then. Leaves the place of a maximized window to the window manager.
     */
    private async HandOver(): Promise<void> {
        const [isMaximized, scale, position] = await Promise.all([this._window.isMaximized(),
            this._window.scaleFactor(), this._window.outerPosition()]);

        if (!isMaximized) {
            const start = position.toLogical(scale);
            await this._window.setPosition(new LogicalPosition(start.x + this._pointer.screenX - this._press.screenX,
                start.y + this._pointer.screenY - this._press.screenY));
        }

        if (!this._end.signal.aborted) {
            this._end.abort();
            await this._window.startDragging();
        }
    }
}