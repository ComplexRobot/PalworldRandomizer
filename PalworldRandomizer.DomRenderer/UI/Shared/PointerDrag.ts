import type { DOMAttributes, PointerEventHandler } from "react";
import { IsByPointer } from "../../Renderer/PointerClicks.ts";
import { type IPoint, PointOf } from "./IPoint.ts";
import { IsLeftPress, LeftButton, LeftButtonBit } from "./MouseButtons.ts";
import { WatchWindow } from "./WatchWindow.ts";

/** What a mouse or pointer event tells of the buttons. */
type Buttons = Pick<MouseEvent, "button" | "buttons" | "ctrlKey">;

/**
 * How a drag ended: with the release of the pointer, with the key Escape, or because the page lost the pointer or the
 * window lost the focus.
 */
type DragEnding = "Released" | "Escaped" | "Lost";

/** A drag that a press of the pointer may become. */
interface IPointerDrag {
    /** How far the pointer goes, across or down, while the press is still a click. Further away, the drag starts. */
    readonly Reach: number;

    /** Takes each new point of the pointer in the window during the drag, the first one when the drag starts. */
    readonly Move: (point: IPoint) => void;

    /** Takes the end of the drag, once for each drag that started. */
    readonly End: (ending: DragEnding) => void;
}

/** The handlers with which an element takes the press that may become a drag. */
type DragHandlers = Pick<DOMAttributes<HTMLElement>, "onPointerDown" | "onPointerMove">;

/** The key that ends a drag. */
const _escapeKey = "Escape";

/** The events of a pointer that move or end a drag. */
const _pointerEvents = ["pointerdown", "pointermove", "pointerup", "pointercancel", "lostpointercapture"] as const;

/** The events by which the browser starts to select text or to drag it, a link or a picture. */
const _browserDragEvents = ["selectstart", "dragstart"] as const;

/** The click of a mouse and the events of the presses before it. */
const _clickEvents = ["pointerdown", "pointermove", "mousedown", "click"] as const;

/** Whether the left button is down. A finger and the tip of a pen count as one. */
function IsLeftDown(event: Buttons): boolean {
    return (event.buttons & LeftButtonBit) !== 0;
}

/**
 * Whether the left button went down with the event. That can be a move of the pointer, because WebKitGTK sends a press
 * as one when it missed the release before, as after a drag of the window under xfwm4.
 */
function IsPress(event: Buttons): boolean {
    return IsLeftPress(event) && IsLeftDown(event);
}

/** Drops the click that the release after a drag makes, unless another press comes first. */
function DropClick(): void {
    const endWatch = WatchWindow(_clickEvents, event => {
        if (event.type === "pointermove" && !IsPress(event)) {
            return;
        }

        endWatch();

        if (event.type === "click" && IsByPointer(event)) {
            event.preventDefault();
            event.stopPropagation();
        }
    });
}

/**
 * The way of a pointer from its press on an element to the end of the drag. The element captures the pointer once the
 * drag starts, so that the moves and the release outside the window reach the page too.
 */
class PointerWay {
    /** The pressed element. */
    private readonly _element: Element;

    /** The number that the browser gives the pointer. */
    private readonly _pointerId: number;

    /** Where the pointer went down. */
    private readonly _start: IPoint;

    /** The drag that the press may become. */
    private readonly _drag: IPointerDrag;

    /** The calls that end the watches of the window. */
    private readonly _endWatches: readonly (() => void)[];

    /** Whether the pointer has moved far enough for the press to be a drag. */
    private _isDragging = false;

    /** Follows the pointer of the number from its press on the element at the point. */
    public constructor(element: Element, pointerId: number, start: IPoint, drag: IPointerDrag) {
        this._element = element;
        this._pointerId = pointerId;
        this._start = start;
        this._drag = drag;
        this._endWatches = [
            WatchWindow(_pointerEvents, event => {
                this.TakePointer(event);
            }),
            WatchWindow(["keydown"], event => {
                this.TakeKey(event);
            }),
            WatchWindow(["blur"], event => {
                this.TakeBlur(event);
            }),
            WatchWindow(["wheel"], event => {
                this.TakeWheel(event);
            }),
            WatchWindow(_browserDragEvents, event => {
                event.preventDefault();
            }),
        ];
    }

    /** Moves or ends the drag as the event of the pointer asks, and leaves the events of other pointers alone. */
    private TakePointer(event: PointerEvent): void {
        if (event.pointerId !== this._pointerId) {
            return;
        }

        if (event.type === "lostpointercapture") {
            this.TakeLostCapture(event);
        } else if (event.type === "pointercancel" || !this._element.isConnected || IsPress(event)) {
            this.End("Lost");
        } else if (IsLeftDown(event)) {
            this.Move(PointOf(event));
        } else {
            this.End(event.button === LeftButton ? "Released" : "Lost");
        }
    }

    /** Ends the drag when the element itself loses the pointer or has left the page, not when an element in it does. */
    private TakeLostCapture(event: PointerEvent): void {
        if (event.target === this._element || !this._element.isConnected) {
            this.End("Lost");
        }
    }

    /** Ends the drag on Escape, which then does nothing else. The drag of an element that has left the page is lost. */
    private TakeKey(event: KeyboardEvent): void {
        if (event.key !== _escapeKey) {
            return;
        }

        if (this._isDragging) {
            event.preventDefault();
            event.stopPropagation();
        }

        this.End(this._element.isConnected ? "Escaped" : "Lost");
    }

    /** Ends the drag when the window loses the focus, not when an element in it does. */
    private TakeBlur(event: FocusEvent): void {
        if (event.target === window) {
            this.End("Lost");
        }
    }

    /** Keeps the wheel from scrolling the page under a drag. */
    private TakeWheel(event: WheelEvent): void {
        if (this._isDragging) {
            event.preventDefault();
        }
    }

    /** Starts the drag when the pointer is far enough from its press, and hands the point to a drag that started. */
    private Move(point: IPoint): void {
        const way = Math.max(Math.abs(point.Left - this._start.Left), Math.abs(point.Top - this._start.Top));

        if (!this._isDragging && way > this._drag.Reach) {
            this._isDragging = true;
            this._element.setPointerCapture(this._pointerId);
        }

        if (this._isDragging) {
            this._drag.Move(point);
        }
    }

    /** Lets go of the pointer and tells a drag that started how it ended. */
    private End(ending: DragEnding): void {
        this._endWatches.forEach(endWatch => {
            endWatch();
        });

        if (this._element.hasPointerCapture(this._pointerId)) {
            this._element.releasePointerCapture(this._pointerId);
        }

        if (this._isDragging) {
            DropClick();
            this._drag.End(ending);
        }
    }
}

/**
 * The handlers of an element that the user drags with the mouse, a pen or a finger. Begin gives the drag that a press
 * on the element at the point may become. During a press, the browser selects no text, and during a drag, the wheel
 * scrolls nothing. The style of the element has to keep a finger from scrolling, with touch-action.
 */
export function PointerDragHandlers(begin: (start: IPoint) => IPointerDrag): DragHandlers {
    /** Follows the pointer of a press of the left button, and of no second finger. */
    const takePress: PointerEventHandler<HTMLElement> = event => {
        if (event.isPrimary && IsPress(event)) {
            const start = PointOf(event);
            new PointerWay(event.currentTarget, event.pointerId, start, begin(start));
        }
    };
    return { onPointerDown: takePress, onPointerMove: takePress };
}