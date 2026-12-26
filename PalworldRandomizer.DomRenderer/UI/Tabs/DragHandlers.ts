import type { DOMAttributes, PointerEvent } from "react";
import { PointOf } from "../Shared/IPoint.ts";
import { IsLeftPress } from "../Shared/MouseButtons.ts";
import type { TabDrag } from "./TabDrag.ts";

/** The bit in buttons of a pointer event that is set while the left button is down. */
const _leftButtonBit = 1;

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

/**
 * Moves the dragged tab to the place in the order that fits the pointer. Draws it at the pointer, by the only style
 * that an entry has, and each other entry in its place.
 */
export function MoveDraggedTab(strip: Element, drag: TabDrag): void {
    strip.querySelector("[style]")?.removeAttribute("style");
    const entries = Array.from(strip.children);
    const shift = drag.Follow(() => [strip, ...entries].map(element => element.getBoundingClientRect()));
    const dragged = entries[shift?.Place ?? -1];

    if (shift !== null && dragged instanceof HTMLElement) {
        dragged.style.transform = `translate(${String(shift.Left)}px, ${String(shift.Top)}px)`;
    }
}

/**
 * Moves the dragged tab when the window scrolls, and ends the drag when the window loses the focus, until the returned
 * call.
 */
export function WatchDrag(strip: Element, drag: TabDrag): () => void {
    const watch = new window.AbortController();
    window.addEventListener("scroll", () => {
        MoveDraggedTab(strip, drag);
    }, { capture: true, signal: watch.signal });
    window.addEventListener("blur", () => {
        drag.End();
        MoveDraggedTab(strip, drag);
    }, { signal: watch.signal });
    return () => {
        watch.abort();
    };
}

/**
 * The handlers of the element whose children are the entries of the strip, which hand the drag the moves of the pointer
 * and its end. The element, which stays in its place while the tabs move, captures the pointer of a drag, so that it
 * also gets the moves and the release outside the window. The drag ends when it loses the capture.
 */
export function StripDragHandlers(drag: TabDrag): Pick<DOMAttributes<HTMLElement>,
    "onPointerMove" | "onPointerUp" | "onPointerCancel" | "onLostPointerCapture"> {
    /** Ends the drag. */
    function End(event: PointerEvent): void {
        drag.End();
        MoveDraggedTab(event.currentTarget, drag);
    }

    return {
        /** Hands the drag the move, and captures the pointer when the drag starts with it. */
        onPointerMove(event) {
            const strip = event.currentTarget;
            const isLeftButtonDown = (event.buttons & _leftButtonBit) !== 0;

            if (drag.Move(PointOf(event), isLeftButtonDown)) {
                strip.setPointerCapture(event.pointerId);
            }

            MoveDraggedTab(strip, drag);
        },
        onPointerUp: End,
        onPointerCancel: End,

        /** Ends the drag when the element itself loses the pointer, not an element in it. */
        onLostPointerCapture(event) {
            if (event.target === event.currentTarget) {
                End(event);
            }
        },
    };
}