import type { PointerEventHandler } from "react";
import type { Area } from "../Shared/Area.ts";
import { ClickReach } from "../Shared/ClickReach.ts";
import { DragPressHandler } from "../Shared/PointerDrag.ts";
import { WatchWindow } from "../Shared/WatchWindow.ts";
import type { TabDrag } from "./TabDrag.ts";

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

/** Moves the dragged tab when the window scrolls under the pointer, until the returned call. */
export function FollowScrolling(strip: Element, drag: TabDrag): () => void {
    return WatchWindow(["scroll"], () => {
        MoveDraggedTab(strip, drag);
    });
}

/**
 * The handler of the presses and the moves of a pointer on the tab of the number, which lets a press become a drag of
 * the tab. The strip captures the pointer, because it stays in its place while the tabs move, and the page below the
 * pointer then gets no events. The wheel goes on scrolling, because rows of tabs can fill the window. A press of
 * another pointer during a drag starts none, because one tab at a time is dragged.
 */
export function TabPressHandler(drag: TabDrag, id: number): PointerEventHandler<HTMLElement> {
    return event => {
        const tab = event.currentTarget;
        const strip = tab.closest("[role=tablist]");

        if (strip === null || drag.IsDragging) {
            return;
        }

        DragPressHandler(start => {
            drag.Press(id, start, tab.getBoundingClientRect());
            return {
                Reach: ClickReach,
                Captor: strip,
                ScrollsByWheel: true,

                /** Moves the tab with the pointer. */
                Move(point) {
                    drag.Move(point);
                    MoveDraggedTab(strip, drag);
                },

                /**
                 * Drops the tab after a release, and leaves it in its new place when the drag is lost. Escape, and a
                 * browser that takes the pointer over to scroll, put it back to its place before the drag.
                 */
                End(ending) {
                    if (ending === "Released") {
                        drag.Drop();
                    } else if (ending === "Lost") {
                        drag.End();
                    } else {
                        drag.Cancel();
                    }

                    MoveDraggedTab(strip, drag);
                },
            };
        })(event);
    };
}