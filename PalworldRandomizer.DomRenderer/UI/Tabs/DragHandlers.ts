import type { DOMAttributes, PointerEvent } from "react";
import { PointOf } from "../Shared/IPoint.ts";
import { IsPointerPress } from "../Shared/MouseButtons.ts";
import { ReleaseWatch } from "../Shared/ReleaseWatch.ts";
import { WatchWindow } from "../Shared/WatchWindow.ts";
import type { Area } from "./Area.ts";
import type { TabDrag } from "./TabDrag.ts";

/** The key that ends a drag and puts the tab back. */
const _cancelKey = "Escape";

/**
 * The handler of the tab of the number that hands the drag each press of the left button on the tab, but none of a
 * second finger. It takes the moves of the pointer too, because WebKitGTK sends a press as one when it missed the
 * release before, as after a drag of the window under xfwm4.
 */
export function TabPressHandler(drag: TabDrag, id: number): (event: PointerEvent) => void {
    return event => {
        if (event.isPrimary && IsPointerPress(event)) {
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

/**
 * Moves the dragged tab while the button is down, and drops it where the pointer came up, also when no move told that
 * point before. Ends the drag once the release is lost. The strip captures the pointer when a move starts the drag.
 */
function FollowPointer(strip: Element, drag: TabDrag, release: ReleaseWatch,
    event: WindowEventMap["pointermove"]): void {
    const state = release.Take(event);

    if (state === "Unclear") {
        return;
    }

    if (state === "Lost") {
        drag.End();
    } else if (drag.Move(PointOf(event)) && state === "Down") {
        strip.setPointerCapture(event.pointerId);
    }

    MoveDraggedTab(strip, drag);

    if (state === "Released") {
        drag.Drop();
        MoveDraggedTab(strip, drag);
    }
}

/**
 * Hands the drag what the pointer does, moves the dragged tab when the window scrolls, ends the drag when the window
 * loses the focus, and puts the tab back on Escape, which then does nothing else, until the returned call. The window
 * takes the events of the pointer, because a fast one can leave the strip, and even come up, before the strip captures
 * it. No second finger moves or drops the tab.
 */
export function WatchDrag(strip: Element, drag: TabDrag): () => void {
    const watch = new window.AbortController();
    const release = new ReleaseWatch();
    const endPointer = WatchWindow(["pointerdown", "pointermove", "pointerup"], event => {
        if (event.isPrimary) {
            FollowPointer(strip, drag, release, event);
        }
    });
    window.addEventListener("scroll", () => {
        MoveDraggedTab(strip, drag);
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
        endPointer();
        watch.abort();
    };
}

/**
 * The handlers of the element whose children are the entries of the strip, which end the drag when the pointer is
 * canceled or the element loses its capture. The element, which stays in its place while the tabs move, captures the
 * pointer of a drag, so that the window also gets the moves and the release outside of it, and the page below the
 * pointer gets neither.
 */
export function StripDragHandlers(drag: TabDrag): Pick<DOMAttributes<HTMLElement>,
    "onPointerCancel" | "onLostPointerCapture"> {
    /** Ends the drag. */
    function End(event: PointerEvent): void {
        drag.End();
        MoveDraggedTab(event.currentTarget, drag);
    }

    return {
        onPointerCancel: End,

        /** Ends the drag when the element itself loses the pointer, not an element in it. */
        onLostPointerCapture(event) {
            if (event.target === event.currentTarget) {
                End(event);
            }
        },
    };
}