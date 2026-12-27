import { invoke } from "@tauri-apps/api/core";
import { PhysicalPosition, type PhysicalSize } from "@tauri-apps/api/dpi";
import { ClickReach } from "../UI/Shared/ClickReach.ts";
import { Distance, type IPoint } from "../UI/Shared/IPoint.ts";
import { IsLeftDown } from "../UI/Shared/MouseButtons.ts";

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

/** The point of the mouse event on the screen. */
function ScreenPoint(event: MouseEvent): IPoint {
    return { Left: event.screenX, Top: event.screenY };
}

/** Whether the pointer is near enough to the press for a click. */
export function IsInClickReach(press: MouseEvent, pointer: MouseEvent): boolean {
    return Distance(ScreenPoint(press), ScreenPoint(pointer)) <= ClickReach;
}

/**
 * A drag of the window that Windows or the window manager of Linux takes over from the page once the pointer is too far
 * from the press for a click. The pressed place of the window then lies under the pointer again.
 */
export class WindowDrag {
    /** The window. */
    private readonly _window: IDraggedWindow;

    /** The press of the button. */
    private readonly _press: MouseEvent;

    /** Ends the part of the page in the drag, at the release of the button or when the system takes over. */
    private readonly _end = new AbortController();

    /** Settles at that end. */
    private readonly _ended = new Promise(resolve => {
        this._end.signal.addEventListener("abort", resolve);
    });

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

    /** Hands the drag over once the pointer is too far away for a click. A move without the left button ends it. */
    private Follow(move: MouseEvent, fail: (error: unknown) => void): void {
        const last = this._pointer;

        if (!IsLeftDown(move)) {
            this._end.abort();
            return;
        }

        if (last === this._press && IsInClickReach(last, move)) {
            return;
        }

        this._pointer = move;

        if (last === this._press) {
            this.HandOver().catch(fail);
        }
    }

    /**
     * Has the host put the pressed place of the window under the pointer and let the system go on from there. When the
     * button is up by then, the host does nothing, and the page moves the window as far as the pointer went.
     */
    private async HandOver(): Promise<void> {
        const isMoving = await invoke<boolean>("StartDrag", {
            across: this._press.clientX / window.innerWidth,
            down: this._press.clientY / window.innerHeight,
        });

        if (isMoving) {
            this._end.abort();
        } else {
            await this._ended;
            await this.MoveToRelease();
        }
    }

    /** Moves the window as far as the pointer went until the release. A maximized window keeps its place. */
    private async MoveToRelease(): Promise<void> {
        const [isMaximized, start, size] = await Promise.all([this._window.isMaximized(),
            this._window.outerPosition(), this._window.innerSize()]);

        if (!isMaximized) {
            // The text size of Windows enlarges the pixels in which the events count, and Tauri's scale leaves it out.
            const scale = size.width / window.outerWidth;
            await this._window.setPosition(new PhysicalPosition(
                Math.round(start.x + (this._pointer.screenX - this._press.screenX) * scale),
                Math.round(start.y + (this._pointer.screenY - this._press.screenY) * scale)));
        }
    }
}