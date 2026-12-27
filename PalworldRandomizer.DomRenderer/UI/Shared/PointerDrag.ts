import type { DOMAttributes, PointerEventHandler } from "react";
import { IsByPointer } from "../../Renderer/PointerClicks.ts";
import { Distance, type IPoint, PointOf } from "./IPoint.ts";
import { IsPointerPress } from "./MouseButtons.ts";
import { ReleaseWatch } from "./ReleaseWatch.ts";
import { WatchWindow } from "./WatchWindow.ts";

/**
 * How a drag ended: with the release of the pointer, with the key Escape, because the browser took the pointer over, as
 * for a finger that scrolls, or because the page lost the pointer or the window lost the focus.
 */
type DragEnding = "Released" | "Escaped" | "Canceled" | "Lost";

/** A drag that a press of the pointer may become. */
interface IPointerDrag {
    /** How far the pointer goes, across or down, while the press is still a click. Further away, the drag starts. */
    readonly Reach: number;

    /** The element that captures the pointer during the drag, or the pressed one without this member. */
    readonly Captor?: Element;

    /** Whether the wheel scrolls the page during the drag. Without this member it does not. */
    readonly ScrollsByWheel?: boolean;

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

/** Drops the click that the release after a drag makes, unless another press comes first. */
function DropClick(): void {
    const endWatch = WatchWindow(_clickEvents, event => {
        if (event.type === "pointermove" && !IsPointerPress(event)) {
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
 * The way of a pointer from its press on an element to the end of the drag. The captor captures the pointer once the
 * drag starts, so that the moves and the release outside the window reach the page too. The window takes the events of
 * the pointer, because a fast one can leave the captor, and even come up, before the captor has it.
 */
class PointerWay {
    /** The pressed element. */
    private readonly _element: Element;

    /** The element that captures the pointer during the drag. */
    private readonly _captor: Element;

    /** The number that the browser gives the pointer. */
    private readonly _pointerId: number;

    /** Where the pointer went down. */
    private readonly _start: IPoint;

    /** The drag that the press may become. */
    private readonly _drag: IPointerDrag;

    /** The calls that end the watches of the window. */
    private readonly _endWatches: readonly (() => void)[];

    /** Tells when the button came up. */
    private readonly _release = new ReleaseWatch();

    /** Whether the pointer has moved far enough for the press to be a drag. */
    private _isDragging = false;

    /** Follows the pointer of the number from its press on the element at the point. */
    public constructor(element: Element, pointerId: number, start: IPoint, drag: IPointerDrag) {
        this._element = element;
        this._captor = drag.Captor ?? element;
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
        } else if (event.type === "pointercancel") {
            this.End("Canceled");
        } else if (!this._element.isConnected || IsPointerPress(event)) {
            this.End("Lost");
        } else {
            this.TakeButton(event);
        }
    }

    /** Moves the drag while the button is down, and ends it where the button came up or once its release is lost. */
    private TakeButton(event: PointerEvent): void {
        const state = this._release.Take(event);

        if (state === "Down" || state === "Released") {
            this.Move(PointOf(event));
        }

        if (state === "Released" || state === "Lost") {
            this.End(state);
        } else if (this._isDragging) {
            this._captor.setPointerCapture(this._pointerId);
        }
    }

    /** Ends the drag when the captor itself loses the pointer or has left the page, not when an element in it does. */
    private TakeLostCapture(event: PointerEvent): void {
        if (event.target === this._captor || !this._captor.isConnected) {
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

    /** Keeps the wheel from scrolling the page under a drag, unless the drag lets it. */
    private TakeWheel(event: WheelEvent): void {
        if (this._isDragging && this._drag.ScrollsByWheel !== true) {
            event.preventDefault();
        }
    }

    /** Starts the drag when the pointer is far enough from its press, and hands the point to a drag that started. */
    private Move(point: IPoint): void {
        if (Distance(point, this._start) > this._drag.Reach) {
            this._isDragging = true;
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

        if (this._captor.hasPointerCapture(this._pointerId)) {
            this._captor.releasePointerCapture(this._pointerId);
        }

        if (this._isDragging) {
            DropClick();
            this._drag.End(ending);
        }
    }
}

/**
 * The handler of both the presses and the moves of a pointer on an element that the user drags with the mouse, a pen or
 * a finger. Begin gives the drag that a press on the element at the point may become. The handler takes no second
 * finger, and only the pointer that pressed moves and ends the drag. During a press, the browser selects no text. The
 * style of the element has to keep a finger from scrolling, with touch-action.
 */
export function DragPressHandler(begin: (start: IPoint) => IPointerDrag): PointerEventHandler<HTMLElement> {
    return event => {
        if (event.isPrimary && IsPointerPress(event)) {
            const start = PointOf(event);
            new PointerWay(event.currentTarget, event.pointerId, start, begin(start));
        }
    };
}

/** The attributes with which an element takes its presses as DragPressHandler does. */
export function PointerDragHandlers(begin: (start: IPoint) => IPointerDrag): DragHandlers {
    const takePress = DragPressHandler(begin);
    return { onPointerDown: takePress, onPointerMove: takePress };
}