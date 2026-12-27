import type { DOMAttributes, PointerEvent } from "react";
import { PointOf } from "../Shared/IPoint.ts";
import { IsLeftPress, LeftButtonBit } from "../Shared/MouseButtons.ts";
import type { Area } from "./Area.ts";
import type { TabDrag } from "./TabDrag.ts";

/** The key that ends a drag and puts the tab back. */
const _cancelKey = "Escape";

/**
 * The handler of the tab of the number that hands the drag each press of the left button on the tab. It takes the moves
 * of the pointer too, because WebKitGTK sends a press as one when it missed the release before, as after a drag of the
 * window under xfwm4.
 */
export function TabPressHandler(drag: TabDrag, id: number): (event: PointerEvent) => void {
    return event => {
        if (IsLeftPress(event)) {
            drag.Press(id, PointOf(event), event.currentTarget.getBoundingClientRect());
        }
    };
}

/** The area of the window, in which its own top left corner is the start. */
function WindowArea(): Area {
    return { left: 0, top: 0, right: window.innerWidth, bottom: window.innerHeight };
}

/**
 * Moves the dragged tab to the place in the order that fits the pointer. Draws it at the pointer, by the only style
 * that an entry has, and each other entry in its place.
 */
export function MoveDraggedTab(strip: Element, drag: TabDrag): void {
    strip.querySelector("[style]")?.removeAttribute("style");
    const entries = Array.from(strip.children);
    const shift = drag.Follow(() =>
        [WindowArea(), ...[strip, ...entries].map(element => element.getBoundingClientRect())]);
    const dragged = entries[shift?.Place ?? -1];

    if (shift !== null && dragged instanceof HTMLElement) {
        dragged.style.transform = `translate(${String(shift.Left)}px, ${String(shift.Top)}px)`;
    }
}

/** Hands the drag the move, and lets the strip capture the pointer when the drag starts with it. */
function FollowPointer(strip: Element, drag: TabDrag,
    event: Pick<PointerEvent, "buttons" | "clientX" | "clientY" | "pointerId">): void {
    if (drag.Move(PointOf(event), (event.buttons & LeftButtonBit) !== 0)) {
        strip.setPointerCapture(event.pointerId);
    }

    MoveDraggedTab(strip, drag);
}

/**
 * Moves the dragged tab when the window scrolls, ends the drag when the window loses the focus, and puts the tab back
 * on Escape, which then does nothing else, until the returned call. Also hands the drag each move beside the strip,
 * because the first move after a press lies there when the pointer is fast, and the strip captures it only then.
 */
export function WatchDrag(strip: Element, drag: TabDrag): () => void {
    const watch = new window.AbortController();
    window.addEventListener("scroll", () => {
        MoveDraggedTab(strip, drag);
    }, { capture: true, signal: watch.signal });
    window.addEventListener("pointermove", event => {
        if (event.target instanceof Node && !strip.contains(event.target)) {
            FollowPointer(strip, drag, event);
        }
    }, { capture: true, signal: watch.signal });
    window.addEventListener("blur", () => {
        drag.End();
        MoveDraggedTab(strip, drag);
    }, { signal: watch.signal });
    window.addEventListener("keydown", event => {
        if (event.key === _cancelKey && drag.IsDragging) {
            event.preventDefault();
            event.stopPropagation();
            drag.Cancel();
            MoveDraggedTab(strip, drag);
        }
    }, { capture: true, signal: watch.signal });
    return () => {
        watch.abort();
    };
}

/**
 * The handlers of the element whose children are the entries of the strip, which hand the drag the moves of the pointer
 * and its end. The element, which stays in its place while the tabs move, captures the pointer of a drag, so that it
 * also gets the moves and the release outside the window, and the page below the pointer gets neither. The drag ends
 * when it loses the capture.
 */
export function StripDragHandlers(drag: TabDrag): Pick<DOMAttributes<HTMLElement>,
    "onPointerMove" | "onPointerUp" | "onPointerCancel" | "onLostPointerCapture"> {
    /** Ends the drag. */
    function End(event: PointerEvent): void {
        drag.End();
        MoveDraggedTab(event.currentTarget, drag);
    }

    return {
        /** Hands the drag the move. */
        onPointerMove(event) {
            FollowPointer(event.currentTarget, drag, event);
        },

        /** Drops the dragged tab where the pointer came up, also when no move told that point before. */
        onPointerUp(event) {
            if (drag.IsDragging) {
                drag.Move(PointOf(event), true);
                MoveDraggedTab(event.currentTarget, drag);
                drag.Drop();
            }

            End(event);
        },
        onPointerCancel: End,

        /** Ends the drag when the element itself loses the pointer, not an element in it. */
        onLostPointerCapture(event) {
            if (event.target === event.currentTarget) {
                End(event);
            }
        },
    };
}