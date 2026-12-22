import { LogicalPosition, LogicalSize, type PhysicalPosition, type PhysicalSize } from "@tauri-apps/api/dpi";
import type { WindowEdge } from "../UI/Host/WindowEdge.js";

/** The least width of the window, in pixels of the page. */
export const LeastWidth = 480;

/** The least height of the window, in pixels of the page. */
export const LeastHeight = 360;

/** What a drag needs of Tauri's window. Tauri's own declaration loses the types of the place and the size. */
export declare interface IDraggedWindow {
    /** Whether the window is maximized. */
    isMaximized(): Promise<boolean>;

    /** The place of the window in the pixels of the screen. */
    outerPosition(): Promise<PhysicalPosition>;

    /** The size of the window in the pixels of the screen. */
    innerSize(): Promise<PhysicalSize>;

    /** The number of pixels of the screen for each pixel of the page. */
    scaleFactor(): Promise<number>;

    /** Moves the window to the place. */
    setPosition(place: LogicalPosition): Promise<void>;

    /** Gives the window the size. */
    setSize(size: LogicalSize): Promise<void>;
}

/** The place of each edge of the window on the screen, in pixels of the page. */
type Edges = Readonly<Record<WindowEdge, number>>;

/** The edges once the drag moved those among them by the distance, none closer to the opposite one than allowed. */
function Resized(start: Edges, dragged: readonly WindowEdge[], right: number, down: number): Edges {
    return {
        Left: dragged.includes("Left") ? Math.min(start.Left + right, start.Right - LeastWidth) : start.Left,
        Top: dragged.includes("Top") ? Math.min(start.Top + down, start.Bottom - LeastHeight) : start.Top,
        Right: dragged.includes("Right") ? Math.max(start.Right + right, start.Left + LeastWidth) : start.Right,
        Bottom: dragged.includes("Bottom") ? Math.max(start.Bottom + down, start.Top + LeastHeight) : start.Bottom,
    };
}

/**
 * A drag that moves the window, or some of its edges, along with the pointer, from the press of the left button on an
 * element until its release.
 */
export class WindowDrag {
    /** The window. */
    private readonly _window: IDraggedWindow;

    /** The press of the button. */
    private readonly _press: PointerEvent;

    /** The edges that the drag moves, none for the whole window. */
    private readonly _dragged: readonly WindowEdge[];

    /** Settles with the edges of the window at the press, or with null for a maximized window, which stays. */
    private readonly _start: Promise<Edges | null>;

    /** The last event of the pointer. */
    private _pointer: PointerEvent;

    /** Whether the window is on its way to the pointer. */
    private _isMoving = false;

    /** Starts the drag of the edges, or of the whole window, at the press. Hands fail each error of the drag. */
    public constructor(window: IDraggedWindow, press: PointerEvent, dragged: readonly WindowEdge[],
        fail: (error: unknown) => void) {
        this._window = window;
        this._press = press;
        this._dragged = dragged;
        this._pointer = press;
        this._start = this.Edges();
        this.Follow().catch(fail);

        if (press.target instanceof HTMLElement) {
            this.Listen(press.target, fail);
        }
    }

    /** Follows the pointer over the whole screen until the release, from the element that got the press. */
    private Listen(element: HTMLElement, fail: (error: unknown) => void): void {
        const released = new AbortController();
        element.setPointerCapture(this._press.pointerId);
        element.addEventListener("lostpointercapture", () => {
            released.abort();
        }, { once: true });
        element.addEventListener("pointermove", event => {
            this._pointer = event;
            this.Follow().catch(fail);
        }, { signal: released.signal });
    }

    /** The edges of the window, or null when it is maximized. */
    private async Edges(): Promise<Edges | null> {
        if (await this._window.isMaximized()) {
            return null;
        }

        const scale = await this._window.scaleFactor();
        const place = (await this._window.outerPosition()).toLogical(scale);
        const size = (await this._window.innerSize()).toLogical(scale);
        return { Left: place.x, Top: place.y, Right: place.x + size.width, Bottom: place.y + size.height };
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
            await this.Move(start, reached.screenX - this._press.screenX, reached.screenY - this._press.screenY);
        }

        this._isMoving = false;
    }

    /** Moves the window, or the dragged edges, by the distance from where they were at the start. */
    private async Move(start: Edges, right: number, down: number): Promise<void> {
        if (this._dragged.length === 0) {
            await this._window.setPosition(new LogicalPosition(start.Left + right, start.Top + down));
            return;
        }

        const edges = Resized(start, this._dragged, right, down);
        await this._window.setSize(new LogicalSize(edges.Right - edges.Left, edges.Bottom - edges.Top));
        await this._window.setPosition(new LogicalPosition(edges.Left, edges.Top));
    }
}