import type { PointerEventHandler } from "react";
import { ClickReach } from "../Shared/ClickReach.ts";
import type { DragEnding } from "../Shared/DragEnding.ts";
import { DragPressHandler } from "../Shared/PointerDrag.ts";
import { WatchWindow } from "../Shared/WatchWindow.ts";
import { WindowArea } from "../Shared/WindowArea.ts";
import type { ITabDrag } from "./ITabDrag.ts";
import { StripSelector } from "./TabElementId.ts";

/**
 * Moves the dragged tab to the place in the order that fits the pointer. Draws it at the pointer, by the only style
 * that an entry has, and each other entry in its place.
 */
export function MoveDraggedTab(strip: Element, drag: ITabDrag): void {
    strip.querySelector("[style]")?.removeAttribute("style");
    const entries = Array.from(strip.children);
    const shift = drag.Follow(() => ({
        Window: WindowArea(),
        Strip: strip.getBoundingClientRect(),
        Entries: entries.map(entry => entry.getBoundingClientRect()),
    }));
    const dragged = entries[shift?.Place ?? -1];

    if (shift !== null && dragged instanceof HTMLElement) {
        dragged.style.transform = `translate(${String(shift.Left)}px, ${String(shift.Top)}px)`;
    }
}

/** Moves the dragged tab when the window scrolls under the pointer, until the returned call. */
export function FollowScrolling(strip: Element, drag: ITabDrag): () => void {
    return WatchWindow(["scroll"], () => {
        MoveDraggedTab(strip, drag);
    });
}

/**
 * Drops the tab after a release, and leaves it in its new place when the drag is lost. Escape, and a browser that takes
 * the pointer over to scroll, put it back to its place before the drag.
 */
function EndDrag(drag: ITabDrag, ending: DragEnding): void {
    if (ending === "Released") {
        drag.Drop();
    } else if (ending === "Lost") {
        drag.End();
    } else {
        drag.Cancel();
    }
}

/**
 * The handler of the presses and the moves of a pointer on the tab of the number, which lets a press become a drag of
 * the tab. The strip captures the pointer, because it stays in its place while the tabs move, and the page below the
 * pointer then gets no events. The wheel goes on scrolling, because rows of tabs can fill the window. A press of
 * another pointer during a drag starts none, because one tab at a time is dragged.
 */
export function TabPressHandler(drag: ITabDrag, id: number): PointerEventHandler<HTMLElement> {
    return event => {
        const tab = event.currentTarget;
        const strip = tab.closest(StripSelector);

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

                /** Ends the drag and draws the tab in its place. */
                End(ending) {
                    EndDrag(drag, ending);
                    MoveDraggedTab(strip, drag);
                },
            };
        })(event);
    };
}