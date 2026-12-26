import { invoke } from "@tauri-apps/api/core";
import { PhysicalPosition, type PhysicalSize } from "@tauri-apps/api/dpi";

/** What a drag needs of Tauri's window. Tauri's own declaration loses the types of the place and the size. */
declare interface IDraggedWindow {
    /** Whether the window is maximized. */
    isMaximized(): Promise<boolean>;

    /** The place of the window in the pixels of the screen. */
    outerPosition(): Promise<PhysicalPosition>;

    /** The size of the window in the pixels of the screen. */
    innerSize(): Promise<PhysicalSize>;

    /** Moves the window to the place. */
    setPosition(place: PhysicalPosition): Promise<void>;
}

/** How far the pointer may go, across and down the screen, during a click or a double click. */
const _clickReach = 4;

/** Whether the pointer is near enough to the press for a click. */
export function IsInClickReach(press: MouseEvent, pointer: MouseEvent): boolean {
    return Math.abs(pointer.screenX - press.screenX) <= _clickReach
        && Math.abs(pointer.screenY - press.screenY) <= _clickReach;
}

/**
 * A drag of the window that Windows or the window manager of Linux takes over from the page once the pointer is too far
 * from the press for a click. The system counts the distance from where the pointer is when it takes over, so the page
 * first moves the window as far as the pointer went.
 */
export class WindowDrag {
    /** The window. */
    private readonly _window: IDraggedWindow;

    /** The press of the button. */
    private readonly _press: MouseEvent;

    /** Ends the part of the page in the drag, at the release of the button or when the system takes over. */
    private readonly _end = new AbortController();

    /** The last event of the pointer, or the press while the pointer is near enough to it for a click. */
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

    /** Notes where the pointer is, and hands the drag over once that is too far away for a click. */
    private Follow(move: MouseEvent, fail: (error: unknown) => void): void {
        const last = this._pointer;

        if (last === this._press && IsInClickReach(last, move)) {
            return;
        }

        this._pointer = move;

        if (last === this._press) {
            this.HandOver().catch(fail);
        }
    }

    /**
     * Moves the window to the pointer and has the host let the system go on from there, which it does not once the
     * button is up. Leaves the place of a maximized window to the system.
     */
    private async HandOver(): Promise<void> {
        const [isMaximized, start, size] = await Promise.all([this._window.isMaximized(),
            this._window.outerPosition(), this._window.innerSize()]);

        if (!isMaximized) {
            // The text size of Windows enlarges the pixels in which the events count, and Tauri's scale leaves it out.
            const scale = size.width / window.outerWidth;
            await this._window.setPosition(new PhysicalPosition(
                Math.round(start.x + (this._pointer.screenX - this._press.screenX) * scale),
                Math.round(start.y + (this._pointer.screenY - this._press.screenY) * scale)));
        }

        this._end.abort();
        await invoke("StartDrag");
    }
}